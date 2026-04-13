"""
Bot de Weeklys de Clientes — Loop diario principal.

Corre todos los días a las 18h Argentina via cron.
Para cada cliente configurado:
  - Si la reunión ya ocurrió → genera y publica POST
  - Si la reunión aún no ocurrió → genera/actualiza PREVIA

Uso:
  python bot.py                  # procesa semana actual
  python bot.py --semana-pasada  # reprocesa semana anterior
  python bot.py --cliente gf     # solo un cliente
  python bot.py --dry-run        # genera pero no publica
"""

import argparse
import json
import logging
import re
import sys
from datetime import datetime, timedelta

import pytz

from config import CLIENTES, CLIENTES_MAP, ClienteWeekly, DIAS_NOMBRE
from graph import (
    download_vtt,
    find_existing_previa,
    find_last_post,
    find_transcript_for_date,
    get_calendar_view,
    get_chat_messages,
    get_transcripts,
    patch_message,
    post_message,
    resolve_meeting_id,
)
from llm import actualizar_accionables_anteriores, analizar_transcript
from openproject import get_horas_periodo, get_tickets_abiertos, get_tickets_por_status, get_tickets_sin_movimiento
from templates import render_post, render_previa

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("bot")

TZ = pytz.timezone("America/Argentina/Buenos_Aires")


# ── Helpers ─────────────────────────────────────────────────

def _lunes_de_semana(dt: datetime) -> datetime:
    """Devuelve el lunes 00:00 de la semana de dt."""
    lunes = dt - timedelta(days=dt.weekday())
    return lunes.replace(hour=0, minute=0, second=0, microsecond=0)


def _viernes_de_semana(dt: datetime) -> datetime:
    """Devuelve el viernes 23:59 de la semana de dt."""
    lunes = _lunes_de_semana(dt)
    viernes = lunes + timedelta(days=4, hours=23, minutes=59, seconds=59)
    return viernes


def _extraer_accionables_de_post(post_msg: dict) -> list[dict]:
    """
    Extrae accionables del HTML de un POST anterior.
    Busca líneas con 📌, ⏳, ✅, 🔴 y extrae tarea y responsable.
    """
    if not post_msg:
        return []

    body = post_msg.get("body", {}).get("content", "")
    accionables = []

    # Buscar patrones de accionables en el HTML
    # 📌 tarea — @responsable — fecha
    # ⏳ tarea — responsable
    patron = re.compile(r"[📌⏳✅🔴]\s*(.+?)(?:\s*—\s*@?([^—<]+))?(?:\s*—\s*([^<]+))?(?:<|$)")
    for match in patron.finditer(body):
        tarea = match.group(1).strip()
        responsable = (match.group(2) or "").strip()
        fecha = (match.group(3) or "").strip()
        if tarea:
            accionables.append({
                "tarea": tarea,
                "responsable": responsable,
                "fecha": fecha,
            })

    return accionables


def _fecha_evento(evento: dict) -> datetime:
    """Extrae la fecha/hora de inicio de un evento de calendario."""
    start = evento.get("start", {})
    dt_str = start.get("dateTime", "")
    tz_str = start.get("timeZone", "America/Argentina/Buenos_Aires")
    try:
        tz = pytz.timezone(tz_str)
    except pytz.UnknownTimeZoneError:
        tz = TZ
    dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = tz.localize(dt)
    return dt


# ── Procesamiento por cliente ───────────────────────────────

def procesar_post(cliente: ClienteWeekly, fecha_reunion: datetime, ahora: datetime, dry_run: bool = False) -> str:
    """Genera y publica el POST de una reunión que ya ocurrió."""
    logger.info(f"[{cliente.alias.upper()}] Modo POST — reunión del {fecha_reunion.strftime('%d/%m')}")

    lunes = _lunes_de_semana(fecha_reunion)

    # 1. Leer mensajes del chat para encontrar POST anterior
    messages = get_chat_messages(cliente.thread_id)
    ultimo_post = find_last_post(messages)
    accionables_previos = _extraer_accionables_de_post(ultimo_post)
    logger.info(f"  Accionables previos encontrados: {len(accionables_previos)}")

    # 2. Obtener y analizar transcript
    analisis = {"temas": [], "accionables": [], "decisiones": []}
    transcript_truncado = False
    vtt_text = None

    try:
        # Resolver meetingId desde el threadId (ya lo tenemos hardcodeado, pero
        # necesitamos el onlineMeetingId para los transcripts)
        # Primero intentamos obtener el evento del calendario para el joinUrl
        cal_start = fecha_reunion.replace(hour=0, minute=0, second=0)
        cal_end = fecha_reunion.replace(hour=23, minute=59, second=59)
        eventos = get_calendar_view(cal_start, cal_end)

        evento = None
        for ev in eventos:
            if ev.get("subject", "").strip().lower() == cliente.weekly_event_subject.strip().lower():
                evento = ev
                break

        if evento:
            join_url = (evento.get("onlineMeeting") or {}).get("joinUrl")
            if join_url:
                meeting = resolve_meeting_id(join_url)
                if meeting:
                    meeting_id = meeting["id"]
                    transcripts = get_transcripts(meeting_id)
                    transcript = find_transcript_for_date(transcripts, fecha_reunion)

                    if transcript:
                        vtt_text = download_vtt(meeting_id, transcript["id"])
                        logger.info(f"  VTT descargado: {len(vtt_text)} chars")

                        # Analizar
                        analisis = analizar_transcript(vtt_text)
                        if analisis.get("chunked"):
                            logger.info(f"  Chunking usado: {analisis['chunks_count']} chunks")
                    else:
                        logger.warning(f"  Sin transcript disponible para {fecha_reunion.strftime('%d/%m')}")
                        analisis["advertencia"] = "Sin transcripción disponible para esta reunión."
            else:
                logger.warning(f"  Evento sin joinUrl")
        else:
            logger.warning(f"  Evento no encontrado en calendario para {fecha_reunion.strftime('%d/%m')}")

    except Exception as e:
        logger.error(f"  Error obteniendo transcript: {e}")
        analisis["advertencia"] = f"Error al obtener transcripción: {e}"

    # 3. Actualizar estado de accionables anteriores con transcript
    if vtt_text and accionables_previos:
        accionables_actualizados = actualizar_accionables_anteriores(accionables_previos, vtt_text)
    else:
        # Sin transcript: marcar todos como ⏳
        accionables_actualizados = [
            {"tarea": a["tarea"], "responsable": a.get("responsable", ""), "estado": "⏳", "nota": "sin transcript para verificar"}
            for a in accionables_previos
        ]

    # 4. Datos de OP
    tickets_por_status = get_tickets_por_status(cliente) if cliente.op_project_id else {}
    horas = get_horas_periodo(cliente, lunes, ahora) if cliente.op_project_id else []
    tickets_sin_mov = get_tickets_sin_movimiento(cliente) if cliente.op_project_id else []

    # 5. Generar HTML
    html = render_post(
        cliente=cliente,
        fecha_reunion=fecha_reunion,
        accionables_actualizados=accionables_actualizados,
        analisis_transcript=analisis,
        tickets_por_status=tickets_por_status,
        horas=horas,
        tickets_sin_mov=tickets_sin_mov,
        generado_at=ahora,
        transcript_truncado=transcript_truncado,
    )

    # 6. Publicar
    if dry_run:
        logger.info(f"  [DRY RUN] POST generado ({len(html)} chars)")
        return "dry_run"

    try:
        result = post_message(cliente.thread_id, html)
        msg_id = result.get("id", "?")
        logger.info(f"  POST publicado OK (messageId: {msg_id})")
        return "post_ok"
    except Exception as e:
        logger.error(f"  Error publicando POST: {e}")
        return f"error: {e}"


def procesar_previa(cliente: ClienteWeekly, fecha_reunion: datetime, ahora: datetime, dry_run: bool = False) -> str:
    """Genera y publica/actualiza la PREVIA de una reunión que aún no ocurrió."""
    logger.info(f"[{cliente.alias.upper()}] Modo PREVIA — reunión del {fecha_reunion.strftime('%d/%m')}")

    lunes = _lunes_de_semana(ahora)

    # 1. Leer mensajes del chat
    messages = get_chat_messages(cliente.thread_id)
    ultimo_post = find_last_post(messages)
    accionables_previos = _extraer_accionables_de_post(ultimo_post)
    previa_existente = find_existing_previa(messages)
    logger.info(f"  Accionables previos: {len(accionables_previos)}, previa existente: {'sí' if previa_existente else 'no'}")

    # 2. Datos de OP
    tickets_por_status = get_tickets_por_status(cliente) if cliente.op_project_id else {}
    horas = get_horas_periodo(cliente, lunes, ahora) if cliente.op_project_id else []
    tickets_sin_mov = get_tickets_sin_movimiento(cliente) if cliente.op_project_id else []

    # 3. Generar HTML
    html = render_previa(
        cliente=cliente,
        fecha_reunion=fecha_reunion,
        accionables_previos=accionables_previos,
        tickets_por_status=tickets_por_status,
        horas=horas,
        tickets_sin_mov=tickets_sin_mov,
        generado_at=ahora,
    )

    # 4. Publicar o editar
    if dry_run:
        logger.info(f"  [DRY RUN] PREVIA generada ({len(html)} chars)")
        return "dry_run"

    try:
        if previa_existente:
            msg_id = previa_existente["id"]
            patch_message(cliente.thread_id, msg_id, html)
            logger.info(f"  PREVIA editada OK (messageId: {msg_id})")
            return "previa_editada"
        else:
            result = post_message(cliente.thread_id, html)
            msg_id = result.get("id", "?")
            logger.info(f"  PREVIA creada OK (messageId: {msg_id})")
            return "previa_creada"
    except Exception as e:
        logger.error(f"  Error publicando PREVIA: {e}")
        return f"error: {e}"


# ── Loop principal ──────────────────────────────────────────

def run(semana_pasada: bool = False, solo_cliente: str = None, dry_run: bool = False):
    """Loop principal: procesa todos los clientes de la semana."""
    ahora = datetime.now(TZ)
    logger.info(f"=== Bot de Weeklys — {ahora.strftime('%A %d/%m/%Y %H:%M')} ===")

    if semana_pasada:
        # Retroceder una semana
        ref = ahora - timedelta(weeks=1)
        logger.info(f"Modo semana pasada: {_lunes_de_semana(ref).strftime('%d/%m')} - {_viernes_de_semana(ref).strftime('%d/%m')}")
    else:
        ref = ahora

    hoy_weekday = ahora.weekday()  # 0=lunes

    # Filtrar clientes
    if solo_cliente:
        clientes = [CLIENTES_MAP[solo_cliente]] if solo_cliente in CLIENTES_MAP else []
        if not clientes:
            logger.error(f"Cliente '{solo_cliente}' no encontrado. Disponibles: {list(CLIENTES_MAP.keys())}")
            return
    else:
        clientes = CLIENTES

    resultados = {}
    pendientes_por_error = []

    for cliente in clientes:
        # Calcular fecha de la reunión de esta semana
        lunes = _lunes_de_semana(ref)
        fecha_reunion = lunes + timedelta(days=cliente.dia)
        # Localizar al timezone
        fecha_reunion = TZ.localize(fecha_reunion.replace(hour=17, minute=0))  # hora aprox de reuniones

        if semana_pasada:
            # En modo semana pasada, todo es POST
            modo = "post"
        elif cliente.dia < hoy_weekday:
            # La reunión ya pasó esta semana
            modo = "post"
        elif cliente.dia == hoy_weekday:
            # La reunión es hoy — a las 18h ya debería haber terminado
            modo = "post"
        else:
            # La reunión aún no ocurrió
            modo = "previa"

        try:
            if modo == "post":
                result = procesar_post(cliente, fecha_reunion, ahora, dry_run)
            else:
                result = procesar_previa(cliente, fecha_reunion, ahora, dry_run)
            resultados[cliente.alias] = result
        except Exception as e:
            logger.error(f"[{cliente.alias.upper()}] Error fatal: {e}")
            resultados[cliente.alias] = f"error_fatal: {e}"
            pendientes_por_error.append(cliente)

    # Segunda ronda para clientes que fallaron (regla de resiliencia)
    if pendientes_por_error:
        logger.info(f"\n=== Reintentando {len(pendientes_por_error)} cliente(s) con error ===")
        for cliente in pendientes_por_error:
            lunes = _lunes_de_semana(ref)
            fecha_reunion = lunes + timedelta(days=cliente.dia)
            fecha_reunion = TZ.localize(fecha_reunion.replace(hour=17, minute=0))

            modo = "post" if (semana_pasada or cliente.dia <= hoy_weekday) else "previa"

            try:
                if modo == "post":
                    result = procesar_post(cliente, fecha_reunion, ahora, dry_run)
                else:
                    result = procesar_previa(cliente, fecha_reunion, ahora, dry_run)
                resultados[cliente.alias] = result
                logger.info(f"  [{cliente.alias.upper()}] Reintento exitoso: {result}")
            except Exception as e:
                logger.error(f"  [{cliente.alias.upper()}] Reintento fallido: {e}")
                resultados[cliente.alias] = f"error_definitivo: {e}"

    # Resumen
    logger.info("\n=== RESUMEN ===")
    for alias, result in resultados.items():
        status = "✅" if "ok" in result or result == "dry_run" else "❌"
        logger.info(f"  {status} {alias.upper()}: {result}")

    errores = [a for a, r in resultados.items() if "error" in r]
    if errores:
        logger.warning(f"\n⚠️ Clientes sin procesar: {', '.join(e.upper() for e in errores)}")


# ── CLI ─────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Bot de Weeklys de Clientes Binetz")
    parser.add_argument("--semana-pasada", action="store_true", help="Procesar semana anterior")
    parser.add_argument("--cliente", type=str, help="Procesar solo un cliente (alias)")
    parser.add_argument("--dry-run", action="store_true", help="Generar sin publicar")
    args = parser.parse_args()

    run(
        semana_pasada=args.semana_pasada,
        solo_cliente=args.cliente,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
