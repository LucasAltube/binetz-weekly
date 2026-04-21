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
from dotenv import load_dotenv

load_dotenv()

from config import CLIENTES, CLIENTES_MAP, ClienteWeekly, DIAS_NOMBRE
from graph import (
    download_vtt,
    find_event_by_subject,
    find_existing_previa,
    find_last_post,
    find_post_this_week,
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
    return lunes.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)


def _viernes_de_semana(dt: datetime) -> datetime:
    """Devuelve el viernes 23:59 de la semana de dt."""
    lunes = _lunes_de_semana(dt)
    viernes = lunes + timedelta(days=4, hours=23, minutes=59, seconds=59)
    return viernes


def _extraer_accionables_de_post(post_msg: dict) -> list[dict]:
    """
    Extrae accionables NUEVOS del HTML de un POST anterior.
    Solo extrae ítems con 📌 (nuevos accionables acordados en la reunión).
    Ignora ⏳/✅/🔴 que son actualizaciones de estado de accionables previos.
    """
    if not post_msg:
        return []

    body = post_msg.get("body", {}).get("content", "")
    accionables = []

    # Solo 📌 = nuevos accionables acordados en la reunión
    patron = re.compile(r"📌\s*(.+?)(?:\s*—\s*@?([^—<\n]+))?(?:\s*—\s*([^<\n]+))?(?:<|$)")
    seen = set()
    for match in patron.finditer(body):
        tarea = match.group(1).strip()
        responsable = (match.group(2) or "").strip()
        fecha = (match.group(3) or "").strip()
        # Deduplicar por tarea normalizada
        key = re.sub(r"\s+", " ", tarea.lower())
        if tarea and key not in seen:
            seen.add(key)
            accionables.append({
                "tarea": tarea,
                "responsable": responsable,
                "fecha": fecha,
            })

    return accionables


def _detect_mode(cliente: ClienteWeekly, ahora: datetime, semana_pasada: bool = False) -> str:
    """Detecta si el bot debe publicar PREVIA o POST para este cliente.

    Lógica:
      - semana_pasada=True → siempre POST (reprocesando)
      - cliente.dia < hoy_weekday → POST (la reunión ya pasó esta semana)
      - cliente.dia == hoy_weekday → POST (la reunión es hoy, el cron corre a las 18h)
      - cliente.dia > hoy_weekday → PREVIA (la reunión aún no ocurrió)
    """
    if semana_pasada:
        return "post"
    hoy = ahora.weekday()
    if cliente.dia <= hoy:
        return "post"
    return "previa"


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

def procesar_post(cliente: ClienteWeekly, fecha_reunion: datetime, ahora: datetime, dry_run: bool = False, force: bool = False, force_new: bool = False) -> str:
    """Genera y publica el POST de una reunión que ya ocurrió."""
    logger.info(f"[{cliente.alias.upper()}] Modo POST — reunión del {fecha_reunion.strftime('%d/%m')}")

    lunes = _lunes_de_semana(fecha_reunion)

    # 1. Leer mensajes del chat para encontrar POST anterior
    messages = get_chat_messages(cliente.thread_id)

    # POST-06: Idempotencia — no duplicar si ya hay POST de esta semana
    lunes_tz = TZ.localize(lunes) if lunes.tzinfo is None else lunes
    post_existente = find_post_this_week(messages, lunes_tz)
    if post_existente and not dry_run and not force and not force_new:
        msg_id = post_existente.get("id", "?")
        logger.info(f"  POST de esta semana ya existe (id={msg_id[:20]}...), omitiendo.")
        return "post_ya_existe"

    ultimo_post = find_last_post(messages)
    accionables_previos = _extraer_accionables_de_post(ultimo_post)
    logger.info(f"  Accionables previos encontrados: {len(accionables_previos)}")

    # 2. Obtener y analizar transcript
    analisis = {"temas": [], "accionables": [], "decisiones": []}
    transcript_truncado = False
    vtt_text = None

    try:
        cal_start = fecha_reunion.replace(hour=0, minute=0, second=0)
        cal_end = fecha_reunion.replace(hour=23, minute=59, second=59)
        eventos = get_calendar_view(cal_start, cal_end)

        evento = find_event_by_subject(eventos, cliente.weekly_event_subject)

        if evento:
            # MODE-02: usar hora real del evento en lugar del hardcodeado 17:00
            fecha_reunion = _fecha_evento(evento)
            logger.info(f"  Hora real del evento: {fecha_reunion.strftime('%H:%M')}")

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
        if force and post_existente and not force_new:
            msg_id_existente = post_existente.get("id", "")
            patch_message(cliente.thread_id, msg_id_existente, html)
            logger.info(f"  POST parcheado OK (messageId: {msg_id_existente})")
            return "post_ok"
        result = post_message(cliente.thread_id, html)
        msg_id = result.get("id", "?")
        degraded = bool(analisis.get("advertencia"))
        if degraded:
            logger.info(f"  POST publicado en modo degradado (sin transcript) (messageId: {msg_id})")
            return "post_degraded"
        logger.info(f"  POST publicado OK (messageId: {msg_id})")
        return "post_ok"
    except Exception as e:
        logger.error(f"  Error publicando POST: {e}")
        return f"error: {e}"


def procesar_previa(cliente: ClienteWeekly, fecha_reunion: datetime, ahora: datetime, dry_run: bool = False) -> str:
    """Genera y publica/actualiza la PREVIA de una reunión que aún no ocurrió."""
    logger.info(f"[{cliente.alias.upper()}] Modo PREVIA — reunión del {fecha_reunion.strftime('%d/%m')}")

    lunes = _lunes_de_semana(ahora)

    # MODE-02: obtener hora real del evento de calendario
    try:
        cal_start = fecha_reunion.replace(hour=0, minute=0, second=0)
        cal_end = fecha_reunion.replace(hour=23, minute=59, second=59)
        eventos_cal = get_calendar_view(cal_start, cal_end)
        evento_real = find_event_by_subject(eventos_cal, cliente.weekly_event_subject)
        if evento_real:
            fecha_reunion = _fecha_evento(evento_real)
            logger.info(f"  Hora real del evento: {fecha_reunion.strftime('%H:%M')}")
    except Exception as e:
        logger.warning(f"  No se pudo obtener hora real del evento: {e}")

    # 1. Leer mensajes del chat
    messages = get_chat_messages(cliente.thread_id)
    ultimo_post = find_last_post(messages)
    accionables_previos = _extraer_accionables_de_post(ultimo_post)
    previa_existente = find_existing_previa(messages, since=lunes)
    if previa_existente:
        previa_created = previa_existente.get("createdDateTime", "?")
        logger.info(f"  Accionables previos: {len(accionables_previos)}, previa existente: sí (id={previa_existente['id']}, creada={previa_created})")
    else:
        logger.info(f"  Accionables previos: {len(accionables_previos)}, previa existente: no")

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


# ── Diagnóstico ─────────────────────────────────────────────

def procesar_diagnose(cliente: ClienteWeekly, ahora: datetime) -> dict:
    """
    Diagnóstico completo de la pipeline para un cliente. No publica nada.
    Retorna un dict con el estado de cada componente.
    """
    logger.info(f"[{cliente.alias.upper()}] === DIAGNÓSTICO ===")
    resultado = {"cliente": cliente.alias, "ok": True, "componentes": {}}

    lunes = _lunes_de_semana(ahora)
    fecha_reunion = TZ.localize(
        (lunes + timedelta(days=cliente.dia)).replace(hour=17, minute=0, second=0, microsecond=0)
    )

    # 1. Calendario
    try:
        cal_start = fecha_reunion.replace(hour=0, minute=0, second=0)
        cal_end = fecha_reunion.replace(hour=23, minute=59, second=59)
        eventos = get_calendar_view(cal_start, cal_end)
        evento = find_event_by_subject(eventos, cliente.weekly_event_subject)
        resultado["componentes"]["calendario"] = {
            "status": "ok" if evento else "warn",
            "eventos_totales": len(eventos),
            "evento_encontrado": bool(evento),
            "subject_buscado": cliente.weekly_event_subject,
        }
        logger.info(f"  Calendario: {len(eventos)} eventos, reunión={'encontrada' if evento else 'NO encontrada'}")
    except Exception as e:
        resultado["componentes"]["calendario"] = {"status": "error", "error": str(e)}
        resultado["ok"] = False
        logger.error(f"  Calendario: ERROR — {e}")
        evento = None

    # 2. Meeting + Transcripts (solo si hay evento con joinUrl)
    join_url = (evento or {}).get("onlineMeeting", {}).get("joinUrl") if evento else None
    if join_url:
        try:
            meeting = resolve_meeting_id(join_url)
            if meeting:
                meeting_id = meeting["id"]
                transcripts = get_transcripts(meeting_id)
                transcript = find_transcript_for_date(transcripts, fecha_reunion)

                resultado["componentes"]["transcripts"] = {
                    "status": "ok" if transcripts else "warn",
                    "meeting_id": meeting_id[:20] + "...",
                    "transcripts_count": len(transcripts),
                    "transcript_para_fecha": bool(transcript),
                }
                logger.info(f"  Meeting resuelto. Transcripts: {len(transcripts)}, para esta fecha: {bool(transcript)}")

                # Intentar descargar VTT si hay transcript
                if transcript:
                    try:
                        vtt = download_vtt(meeting_id, transcript["id"])
                        resultado["componentes"]["vtt"] = {
                            "status": "ok",
                            "chars": len(vtt),
                            "preview": vtt[:200].replace("\n", " "),
                        }
                        logger.info(f"  VTT descargado: {len(vtt)} chars. Preview: {vtt[:100]!r}")
                    except Exception as e:
                        resultado["componentes"]["vtt"] = {"status": "error", "error": str(e)}
                        resultado["ok"] = False
                        logger.error(f"  VTT: ERROR — {e}")
            else:
                resultado["componentes"]["transcripts"] = {"status": "warn", "detail": "Meeting no resuelto desde joinUrl"}
        except Exception as e:
            resultado["componentes"]["transcripts"] = {"status": "error", "error": str(e)}
            resultado["ok"] = False
            logger.error(f"  Transcripts: ERROR — {e}")
    else:
        resultado["componentes"]["transcripts"] = {
            "status": "skip",
            "detail": "Sin joinUrl en el evento de calendario (o evento no encontrado)"
        }

    # 3. OpenProject queries
    if cliente.op_project_id:
        try:
            tickets = get_tickets_abiertos(cliente)
            horas = get_horas_periodo(cliente, lunes, ahora)
            sin_mov = get_tickets_sin_movimiento(cliente)
            resultado["componentes"]["openproject"] = {
                "status": "ok",
                "mode": cliente.op_query_mode,
                "project_id": cliente.op_project_id,
                "tickets_abiertos": len(tickets),
                "horas_semana": sum(float(h.get("horas", 0)) for h in horas),
                "tickets_sin_movimiento": len(sin_mov),
            }
            logger.info(f"  OP ({cliente.op_query_mode}): {len(tickets)} tickets, {len(horas)} personas con horas, {len(sin_mov)} sin movimiento")
        except Exception as e:
            resultado["componentes"]["openproject"] = {"status": "error", "error": str(e)}
            resultado["ok"] = False
            logger.error(f"  OpenProject: ERROR — {e}")
    else:
        resultado["componentes"]["openproject"] = {"status": "skip", "detail": "op_project_id no configurado"}

    # 4. Chat accesible
    try:
        messages = get_chat_messages(cliente.thread_id, top=5)
        resultado["componentes"]["chat"] = {"status": "ok", "mensajes_recientes": len(messages)}
        logger.info(f"  Chat: {len(messages)} mensajes recientes leídos OK")
    except Exception as e:
        resultado["componentes"]["chat"] = {"status": "error", "error": str(e)}
        resultado["ok"] = False
        logger.error(f"  Chat: ERROR — {e}")

    return resultado


# ── Loop principal ──────────────────────────────────────────

def run(semana_pasada: bool = False, solo_cliente: str = None, dry_run: bool = False, diagnose: bool = False, force: bool = False, force_new: bool = False, force_previa: bool = False):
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
        # Modo diagnóstico: no publica nada, solo valida la pipeline
        if diagnose:
            try:
                resultado = procesar_diagnose(cliente, ahora)
                resultados[cliente.alias] = "diagnose_ok" if resultado["ok"] else "diagnose_warn"
            except Exception as e:
                logger.error(f"[{cliente.alias.upper()}] Error en diagnóstico: {e}")
                resultados[cliente.alias] = f"error_fatal: {e}"
                pendientes_por_error.append(cliente)
            continue

        # Calcular fecha de la reunión de esta semana
        lunes = _lunes_de_semana(ref)
        fecha_reunion = lunes + timedelta(days=cliente.dia)
        # Localizar al timezone
        fecha_reunion = TZ.localize(fecha_reunion.replace(hour=17, minute=0))  # hora aprox de reuniones

        modo = _detect_mode(cliente, ahora, semana_pasada)
        if force_previa:
            modo = "previa"

        try:
            if modo == "post":
                result = procesar_post(cliente, fecha_reunion, ahora, dry_run, force, force_new)
            else:
                result = procesar_previa(cliente, fecha_reunion, ahora, dry_run)
            resultados[cliente.alias] = result
        except Exception as e:
            logger.error(f"[{cliente.alias.upper()}] Error fatal: {e}")
            resultados[cliente.alias] = f"error_fatal: {e}"
            pendientes_por_error.append(cliente)

        # Structured log por cliente (OBS-01)
        _raw = resultados.get(cliente.alias, "error")
        _log_res = (
            "error" if isinstance(_raw, str) and "error" in _raw
            else "degraded" if _raw == "post_degraded"
            else "post_ya_existe" if _raw == "post_ya_existe"
            else "ok"
        )
        logger.info(json.dumps({
            "ts": datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S"),
            "cliente": cliente.alias,
            "modo": modo,
            "resultado": _log_res,
        }, ensure_ascii=False))

    # Segunda ronda para clientes que fallaron (regla de resiliencia)
    if pendientes_por_error:
        logger.info(f"\n=== Reintentando {len(pendientes_por_error)} cliente(s) con error ===")
        for cliente in pendientes_por_error:
            lunes = _lunes_de_semana(ref)
            fecha_reunion = lunes + timedelta(days=cliente.dia)
            fecha_reunion = TZ.localize(fecha_reunion.replace(hour=17, minute=0))

            modo = _detect_mode(cliente, ahora, semana_pasada)

            try:
                if modo == "post":
                    result = procesar_post(cliente, fecha_reunion, ahora, dry_run, force, force_new)
                else:
                    result = procesar_previa(cliente, fecha_reunion, ahora, dry_run)
                resultados[cliente.alias] = result
                logger.info(f"  [{cliente.alias.upper()}] Reintento exitoso: {result}")
            except Exception as e:
                logger.error(f"  [{cliente.alias.upper()}] Reintento fallido: {e}")
                resultados[cliente.alias] = f"error_definitivo: {e}"

            # Structured log reintento (OBS-01)
            _raw = resultados.get(cliente.alias, "error")
            _log_res = (
                "error" if isinstance(_raw, str) and "error" in _raw
                else "degraded" if _raw == "post_degraded"
                else "post_ya_existe" if _raw == "post_ya_existe"
                else "ok"
            )
            logger.info(json.dumps({
                "ts": datetime.now(TZ).strftime("%Y-%m-%dT%H:%M:%S"),
                "cliente": cliente.alias,
                "modo": modo,
                "resultado": _log_res,
            }, ensure_ascii=False))

    # Resumen
    logger.info("\n=== RESUMEN ===")
    for alias, result in resultados.items():
        status = "✅" if ("ok" in result or result in ("dry_run", "previa_creada", "previa_editada", "post_ya_existe")) else ("⚠️" if "degraded" in result else "❌")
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
    parser.add_argument("--force", action="store_true", help="Forzar publicación — parchea post existente si lo hay")
    parser.add_argument("--force-new", action="store_true", help="Forzar mensaje NUEVO — ignora idempotencia y no parchea")
    parser.add_argument("--previa", action="store_true", help="Forzar modo PREVIA — útil para generar previa antes de una reunión que es hoy")
    parser.add_argument("--diagnose", action="store_true", help="Diagnóstico sin publicar — valida la pipeline end-to-end")
    args = parser.parse_args()

    run(
        semana_pasada=args.semana_pasada,
        solo_cliente=args.cliente,
        dry_run=args.dry_run,
        diagnose=args.diagnose,
        force=args.force,
        force_new=args.force_new,
        force_previa=args.previa,
    )


if __name__ == "__main__":
    main()
