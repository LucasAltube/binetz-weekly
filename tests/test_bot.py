"""
Tests unitarios para la detección de modo PREVIA/POST en bot.py.

Usa _detect_mode() — función pura extraída del loop de run().
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytz
from datetime import datetime
from config import ClienteWeekly
from bot import _detect_mode

TZ = pytz.timezone("America/Argentina/Buenos_Aires")


# ── Fixture de cliente (jueves, dia=3) ──────────────────────
CLIENTE_JUEVES = ClienteWeekly(
    alias="gf",
    dia=3,  # jueves
    weekly_event_subject="GF - Weekly",
    op_project_id=None,
    thread_id="x",
)

CLIENTE_LUNES = ClienteWeekly(
    alias="ib",
    dia=0,  # lunes
    weekly_event_subject="IB - Weekly",
    op_project_id=None,
    thread_id="x",
)

CLIENTE_MIERCOLES = ClienteWeekly(
    alias="fra",
    dia=2,  # miércoles
    weekly_event_subject="FRA - Weekly",
    op_project_id=None,
    thread_id="x",
)


def _ahora(weekday: int) -> datetime:
    """Devuelve un datetime con el weekday dado (lun=0..vie=4)."""
    # Semana del 20 al 24 de abril 2026
    dias = {0: 20, 1: 21, 2: 22, 3: 23, 4: 24}
    return TZ.localize(datetime(2026, 4, dias[weekday], 18, 0))


# ── Tests ────────────────────────────────────────────────────

def test_modo_previa_dia_futuro():
    """Cliente con reunión el jueves, hoy es lunes → PREVIA."""
    ahora = _ahora(0)  # lunes
    assert _detect_mode(CLIENTE_JUEVES, ahora) == "previa"


def test_modo_previa_dia_futuro_martes():
    """Cliente con reunión el jueves, hoy es martes → PREVIA."""
    ahora = _ahora(1)  # martes
    assert _detect_mode(CLIENTE_JUEVES, ahora) == "previa"


def test_modo_post_dia_pasado():
    """Cliente con reunión el lunes, hoy es miércoles → POST."""
    ahora = _ahora(2)  # miércoles
    assert _detect_mode(CLIENTE_LUNES, ahora) == "post"


def test_modo_post_dia_hoy():
    """Cliente con reunión el miércoles, hoy es miércoles → POST (cron a las 18h)."""
    ahora = _ahora(2)  # miércoles
    assert _detect_mode(CLIENTE_MIERCOLES, ahora) == "post"


def test_modo_post_semana_pasada():
    """semana_pasada=True siempre retorna POST, independiente del día."""
    ahora = _ahora(0)  # lunes
    assert _detect_mode(CLIENTE_JUEVES, ahora, semana_pasada=True) == "post"
    assert _detect_mode(CLIENTE_MIERCOLES, ahora, semana_pasada=True) == "post"
    assert _detect_mode(CLIENTE_LUNES, ahora, semana_pasada=True) == "post"


def test_modo_post_viernes_para_cliente_lunes():
    """Cliente con reunión el lunes, hoy es viernes → POST."""
    ahora = _ahora(4)  # viernes
    assert _detect_mode(CLIENTE_LUNES, ahora) == "post"


def test_modo_previa_miercoles_para_cliente_jueves():
    """Cliente con reunión el jueves, hoy es miércoles → PREVIA."""
    ahora = _ahora(2)  # miércoles
    assert _detect_mode(CLIENTE_JUEVES, ahora) == "previa"
