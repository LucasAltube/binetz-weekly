"""
Templates HTML para mensajes de PREVIA y POST en Teams.

Teams soporta un subset de HTML: <b>, <i>, <br>, <ul>/<li>, <h1>-<h3>, <pre>, <hr>.
NO soporta markdown ni estilos CSS. Los emojis van en texto plano.
"""

from datetime import datetime
from config import ClienteWeekly, DIAS_NOMBRE


def _formato_fecha(dt: datetime) -> str:
    dia = DIAS_NOMBRE.get(dt.weekday(), "")
    return f"{dia} {dt.strftime('%d/%m/%Y')}"


def _tickets_resumen_html(tickets_por_status: dict[str, int]) -> str:
    if not tickets_por_status:
        return "<i>Sin datos de OP disponibles para este cliente.</i>"
    items = [f"<li><b>{status}</b>: {count}</li>" for status, count in sorted(tickets_por_status.items())]
    return f"<ul>{''.join(items)}</ul>"


def _horas_resumen_html(horas: list[dict]) -> str:
    if not horas:
        return "<i>Sin horas registradas en el período.</i>"
    items = []
    for h in horas:
        items.append(f"<li>{h['usuario']}: <b>{float(h['horas']):.1f}h</b> ({h['project_name']})</li>")
    return f"<ul>{''.join(items)}</ul>"


def _tickets_sin_movimiento_html(tickets: list[dict]) -> str:
    if not tickets:
        return "<i>Todos los tickets tuvieron actividad reciente.</i>"
    items = []
    for t in tickets:
        assignee = t.get("assignee") or "sin asignar"
        items.append(
            f"<li>#{t['id']} — {t['subject']} ({t['status']}, {assignee}) "
            f"— <b>{t['dias_sin_movimiento']} días sin movimiento</b></li>"
        )
    return f"<ul>{''.join(items)}</ul>"


# ── PREVIA ──────────────────────────────────────────────────

def render_previa(
    cliente: ClienteWeekly,
    fecha_reunion: datetime,
    accionables_previos: list[dict],
    tickets_por_status: dict[str, int],
    horas: list[dict],
    tickets_sin_mov: list[dict],
    generado_at: datetime,
) -> str:
    """Genera HTML del mensaje de PREVIA para el chat de Teams."""

    # Accionables del POST anterior
    if accionables_previos:
        acc_items = []
        for a in accionables_previos:
            tarea = a.get("tarea", a.get("text", "?"))
            resp = a.get("responsable", "")
            acc_items.append(f"<li>⏳ {tarea}" + (f" — {resp}" if resp else "") + "</li>")
        acc_html = f"<ul>{''.join(acc_items)}</ul>"
    else:
        acc_html = "<i>No hay accionables documentados del post anterior. Sugerencia: arrancar con un repaso del estado de tickets.</i>"

    # Sugerencias de agenda
    sugerencias = []
    if tickets_sin_mov:
        sugerencias.append(f"Revisar {len(tickets_sin_mov)} ticket(s) con +30 días sin movimiento")
    total = sum(tickets_por_status.values()) if tickets_por_status else 0
    if total > 20:
        sugerencias.append(f"Priorizar: hay {total} tickets activos en el proyecto")
    if not sugerencias:
        sugerencias.append("No se detectaron anomalías destacables en OP")

    sugerencias_html = "<ul>" + "".join(f"<li>{s}</li>" for s in sugerencias) + "</ul>"

    return f"""<h2>📅 Previa Weekly — {cliente.alias.upper()}</h2>
<b>Reunión:</b> {_formato_fecha(fecha_reunion)}<br>
<i>Última actualización: {generado_at.strftime('%d/%m %H:%M')}</i>
<hr>

<h3>🗂️ AGENDA SUGERIDA</h3>
<b>Basada en accionables pendientes del post anterior:</b>
{acc_html}
<hr>

<h3>📊 CONTEXTO PARA LA REUNIÓN (OpenProject)</h3>
<b>Estado de tickets:</b>
{_tickets_resumen_html(tickets_por_status)}
<b>Horas de la semana en curso:</b>
{_horas_resumen_html(horas)}
<hr>

<h3>💡 SUGERENCIAS DE AGENDA</h3>
{sugerencias_html}

{_tickets_sin_movimiento_html(tickets_sin_mov) if tickets_sin_mov else ""}
<hr>
<i>Previa generada automáticamente por el bot de Weekly.</i>"""


# ── POST ────────────────────────────────────────────────────

def render_post(
    cliente: ClienteWeekly,
    fecha_reunion: datetime,
    accionables_actualizados: list[dict],
    analisis_transcript: dict,
    tickets_por_status: dict[str, int],
    horas: list[dict],
    tickets_sin_mov: list[dict],
    generado_at: datetime,
    transcript_truncado: bool = False,
) -> str:
    """Genera HTML del mensaje POST para el chat de Teams."""

    # POST-05: Banner de modo degradado al tope si no hay transcript
    advertencia = analisis_transcript.get("advertencia", "")
    if advertencia:
        degraded_banner = f"""<h3>⚠️ POST PARCIAL — SIN TRANSCRIPCIÓN</h3>
<b>{advertencia}</b><br>
<i>Los temas y accionables de la reunión no pudieron extraerse automáticamente. Completar manualmente si es necesario.</i>
<hr>

"""
    else:
        degraded_banner = ""

    # Sección 1: Estado de accionables anteriores
    if accionables_actualizados:
        s1_items = []
        for a in accionables_actualizados:
            estado = a.get("estado", "⏳")
            tarea = a.get("tarea", "?")
            nota = a.get("nota", "")
            s1_items.append(f"<li>{estado} {tarea}" + (f" — <i>{nota}</i>" if nota else "") + "</li>")
        s1_html = f"<ul>{''.join(s1_items)}</ul>"
    else:
        s1_html = "<i>No había accionables previos documentados.</i>"

    # Sección 2: Temas tratados y nuevos accionables
    temas = analisis_transcript.get("temas", [])
    nuevos_acc = analisis_transcript.get("accionables", [])

    if transcript_truncado:
        s2_warn = "<br><b>⚠️ Transcripción parcial. Los temas y accionables pueden estar incompletos.</b><br>"
    else:
        s2_warn = ""

    temas_html = "<ul>" + "".join(f"<li>{t}</li>" for t in temas) + "</ul>" if temas else "<i>Sin temas extraídos.</i>"

    if nuevos_acc:
        acc_items = []
        for a in nuevos_acc:
            resp = a.get("responsable", "sin asignar")
            fecha = a.get("fecha", "")
            acc_items.append(f"<li>📌 {a['tarea']} — @{resp}" + (f" — {fecha}" if fecha else "") + "</li>")
        nuevos_html = f"<ul>{''.join(acc_items)}</ul>"
    else:
        nuevos_html = "<i>No se identificaron accionables nuevos en la reunión.</i>"

    # Sección 3: Modificaciones sugeridas en OP
    decisiones = analisis_transcript.get("decisiones", [])
    if decisiones:
        s3_html = "<ul>" + "".join(f"<li>[ ] {d}</li>" for d in decisiones) + "</ul>"
    else:
        s3_html = "<i>No se identificaron modificaciones pendientes en OP.</i>"

    # Sección 4: Sugerencias sobre OP
    s4_parts = []
    if tickets_sin_mov:
        s4_parts.append(f"<b>Tickets con +30 días sin movimiento ({len(tickets_sin_mov)}):</b>")
        s4_parts.append(_tickets_sin_movimiento_html(tickets_sin_mov))

    total = sum(tickets_por_status.values()) if tickets_por_status else 0
    s4_parts.append(f"<b>Total tickets activos:</b> {total}")
    s4_parts.append(f"<b>Distribución:</b> {_tickets_resumen_html(tickets_por_status)}")
    s4_parts.append(f"<b>Horas del período:</b> {_horas_resumen_html(horas)}")

    s4_html = "<br>".join(s4_parts)

    return f"""<h2>📋 Post Weekly — {cliente.alias.upper()}</h2>
<b>Reunión:</b> {_formato_fecha(fecha_reunion)}<br>
<i>Generado: {generado_at.strftime('%d/%m %H:%M')}</i>
<hr>

{degraded_banner}<h3>📋 SECCIÓN 1 — Estado de accionables de la reunión anterior</h3>
{s1_html}
<hr>

<h3>🗣️ SECCIÓN 2 — Temas tratados hoy y nuevos accionables</h3>
{s2_warn}
<b>Temas tratados:</b>
{temas_html}
<b>Nuevos accionables:</b>
{nuevos_html}
<hr>

<h3>🔧 SECCIÓN 3 — Modificaciones en OP a realizar</h3>
{s3_html}
<hr>

<h3>💡 SECCIÓN 4 — Sugerencias adicionales sobre OP</h3>
{s4_html}
<hr>
<i>Post generado automáticamente por el bot de Weekly.</i>"""
