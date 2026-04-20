"""
Tests unitarios para templates.py — render_previa() y render_post().

Sin llamadas externas (Graph, OP, LLM). Todo local.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from config import ClienteWeekly
from templates import render_previa, render_post


# ── Fixtures ────────────────────────────────────────────────

CLIENTE = ClienteWeekly(
    alias="tst",
    dia=2,
    weekly_event_subject="TST - Weekly Interna",
    op_project_id=None,
    thread_id="x",
)

FECHA = datetime(2026, 4, 22, 17, 0)  # miércoles
GENERADO = datetime(2026, 4, 20, 18, 0)


# ── Tests render_previa ──────────────────────────────────────

def test_render_previa_html_structure():
    html = render_previa(CLIENTE, FECHA, [], {}, [], [], GENERADO)
    assert "<h2>" in html
    assert "Previa Weekly" in html
    assert "TST" in html  # alias uppercase
    assert "22/04/2026" in html
    assert "AGENDA" in html
    assert "CONTEXTO" in html


def test_render_previa_sin_accionables():
    html = render_previa(CLIENTE, FECHA, [], {}, [], [], GENERADO)
    assert "No hay accionables documentados" in html


def test_render_previa_con_accionables():
    accionables = [{"tarea": "Revisar presupuesto", "responsable": "Ana"}]
    html = render_previa(CLIENTE, FECHA, accionables, {}, [], [], GENERADO)
    assert "Revisar presupuesto" in html
    assert "Ana" in html


def test_render_previa_tickets_por_status():
    tickets_por_status = {"In Progress": 5, "New": 3}
    html = render_previa(CLIENTE, FECHA, [], tickets_por_status, [], [], GENERADO)
    assert "In Progress" in html
    assert "New" in html


def test_render_previa_tickets_sin_movimiento():
    tickets_sin_mov = [
        {"id": 42, "subject": "Fix bug X", "status": "In Progress",
         "assignee": "Luis", "dias_sin_movimiento": 45}
    ]
    html = render_previa(CLIENTE, FECHA, [], {}, [], tickets_sin_mov, GENERADO)
    assert "días sin movimiento" in html
    assert "Fix bug X" in html


def test_render_previa_horas():
    horas = [{"usuario": "Pedro", "horas": "3.5", "project_name": "TST"}]
    html = render_previa(CLIENTE, FECHA, [], {}, horas, [], GENERADO)
    assert "Pedro" in html
    assert "3.5h" in html


# ── Tests render_post ────────────────────────────────────────

def test_render_post_no_banner():
    """Sin 'advertencia' → NO incluye banner POST PARCIAL."""
    analisis = {"temas": ["Tema A"], "accionables": [], "decisiones": []}
    html = render_post(CLIENTE, FECHA, [], analisis, {}, [], [], GENERADO)
    assert "POST PARCIAL" not in html


def test_render_post_degraded_banner():
    """Con 'advertencia' → banner ⚠️ al tope."""
    analisis = {"advertencia": "Sin transcripción disponible para esta reunión."}
    html = render_post(CLIENTE, FECHA, [], analisis, {}, [], [], GENERADO)
    assert "POST PARCIAL" in html
    assert "Sin transcripción disponible" in html
    # El banner debe aparecer ANTES de SECCIÓN 1
    pos_banner = html.index("POST PARCIAL")
    pos_s1 = html.index("SECCIÓN 1")
    assert pos_banner < pos_s1, "El banner degradado debe estar antes de SECCIÓN 1"


def test_render_post_temas():
    analisis = {"temas": ["Tema A", "Tema B"], "accionables": [], "decisiones": []}
    html = render_post(CLIENTE, FECHA, [], analisis, {}, [], [], GENERADO)
    assert "Tema A" in html
    assert "Tema B" in html


def test_render_post_transcript_truncado():
    analisis = {"temas": [], "accionables": [], "decisiones": []}
    html = render_post(CLIENTE, FECHA, [], analisis, {}, [], [], GENERADO,
                       transcript_truncado=True)
    assert "Transcripción parcial" in html


def test_render_post_accionables_actualizados():
    accionables = [{"tarea": "Deploy prod", "responsable": "Marcos",
                    "estado": "✅", "nota": "Completado el lunes"}]
    analisis = {"temas": [], "accionables": [], "decisiones": []}
    html = render_post(CLIENTE, FECHA, accionables, analisis, {}, [], [], GENERADO)
    assert "Deploy prod" in html
    assert "Completado el lunes" in html


def test_render_post_html_structure():
    analisis = {"temas": [], "accionables": [], "decisiones": []}
    html = render_post(CLIENTE, FECHA, [], analisis, {}, [], [], GENERADO)
    assert "<h2>" in html
    assert "Post Weekly" in html
    assert "TST" in html
    assert "SECCIÓN 1" in html
    assert "SECCIÓN 2" in html
    assert "SECCIÓN 3" in html
    assert "SECCIÓN 4" in html
