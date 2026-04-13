"""
Configuración de clientes y constantes del bot de weeklys.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ClienteWeekly:
    alias: str
    dia: int  # 0=lunes, 1=martes, ..., 4=viernes
    weekly_event_subject: str
    op_project_id: Optional[int]
    thread_id: str
    # Reglas especiales
    op_query_mode: str = "tree"  # "tree" = parent_id + subproyectos, "flat" = solo project_id directo


CLIENTES = [
    ClienteWeekly(
        alias="ib",
        dia=0,
        weekly_event_subject="IB - Weekly Interna",
        op_project_id=12,
        thread_id="19:meeting_NjVkOTIwNDUtYjBjMS00NDU5LWExNDgtZjFkYjk1MDFhY2Iw@thread.v2",
    ),
    ClienteWeekly(
        alias="cot",
        dia=0,
        weekly_event_subject="COT - Weekly Interna",
        op_project_id=180,
        thread_id="19:meeting_ZWJlMjFmNDItNmQ5MC00MmVlLWEwNDYtOTNiMTY1NzEzYjFh@thread.v2",
    ),
    ClienteWeekly(
        alias="jan",
        dia=0,
        weekly_event_subject="JAN - Weekly Interna",
        op_project_id=13,
        thread_id="19:meeting_ZGVjNzUxZjgtY2I1Ny00MTRiLTlkZjEtZjg2OTUwNTY0NGYy@thread.v2",
    ),
    ClienteWeekly(
        alias="jdt",
        dia=1,
        weekly_event_subject="JDT - Weekly Interna",
        op_project_id=15,
        thread_id="19:meeting_ZjVkMTc5YzEtOWYwYi00ZGY0LWFmYWMtYzU3ZDQ5ODNjODYy@thread.v2",
    ),
    ClienteWeekly(
        alias="cab",
        dia=1,
        weekly_event_subject="CAB - Weekly Intena",  # typo intencional, asi esta en Teams
        op_project_id=None,
        thread_id="19:meeting_YjI2ZjFlMDItY2M4OS00NmJiLTgyZDUtMTI5Yzc5NTE0YzVl@thread.v2",
    ),
    ClienteWeekly(
        alias="fra",
        dia=2,
        weekly_event_subject="FRA - Weekly Interna",
        op_project_id=122,
        thread_id="19:meeting_N2YyMGQ5OGYtNmFjYi00NDIwLTg4M2MtYTA3YzE4MjU3OTVk@thread.v2",
    ),
    ClienteWeekly(
        alias="voy",
        dia=2,
        weekly_event_subject="VOY - Weekly Interna",
        op_project_id=107,
        thread_id="19:meeting_ZjE0OWJlZjUtMGRjYi00YjliLTlkMWEtMTI3ZDU1MDg0ZTRh@thread.v2",
    ),
    ClienteWeekly(
        alias="rip",
        dia=2,
        weekly_event_subject="RIP - Weekly Interna",
        op_project_id=124,
        thread_id="19:meeting_M2MyYjg0ZWQtOWRlNi00YjM3LWIyNzMtNDZiNTJkMjA0ZmFl@thread.v2",
    ),
    ClienteWeekly(
        alias="binid",
        dia=2,
        weekly_event_subject="BIN - Weekly I+D",
        op_project_id=251,
        thread_id="19:meeting_NmM4ZWFhNDQtMzAyYy00MTRkLWI5NmQtMDhmYzE2NDA2NzQ2@thread.v2",
        op_query_mode="flat",  # I+D: NO usar parent_id, solo project_id = 251 directo
    ),
    ClienteWeekly(
        alias="gf",
        dia=3,
        weekly_event_subject="GF - Weekly Interna",
        op_project_id=11,
        thread_id="19:meeting_ZTA1MDI2NzYtMDM1ZS00ZmYzLWFlY2MtZTU2ZWNhODg4NTNl@thread.v2",
    ),
]

# Mapeo alias -> cliente para acceso rápido
CLIENTES_MAP = {c.alias: c for c in CLIENTES}

# Días de la semana en español
DIAS_NOMBRE = {0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes"}

# Status IDs terminales en OpenProject — SIEMPRE excluir estos
OP_STATUS_TERMINAL_IDS = (12, 14, 15)  # Closed, Rejected, Done

# Graph API base
GRAPH_BASE = "https://graph.microsoft.com/v1.0"

# Scopes necesarios para MSAL
MS365_SCOPES = [
    "Calendars.Read",
    "Chat.ReadWrite",
    "OnlineMeetings.Read",
    "OnlineMeetingTranscript.Read.All",
]
