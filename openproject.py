"""
Cliente de OpenProject — queries SQL directas a PostgreSQL.

Todas las queries respetan las reglas críticas:
- p.active = true (excluir proyectos archivados)
- s.id NOT IN (12, 14, 15) (excluir Closed, Rejected, Done)
"""

import logging
import os
from datetime import datetime
from typing import Optional

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

from config import ClienteWeekly, OP_STATUS_TERMINAL_IDS

load_dotenv()
logger = logging.getLogger(__name__)


def _connect():
    return psycopg2.connect(
        host=os.getenv("OP_DB_HOST"),
        port=int(os.getenv("OP_DB_PORT", "5432")),
        dbname=os.getenv("OP_DB_NAME", "openproject"),
        user=os.getenv("OP_DB_USER"),
        password=os.getenv("OP_DB_PASSWORD"),
    )


def _query(sql: str, params: tuple = ()) -> list[dict]:
    with _connect() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]


def get_tickets_abiertos(cliente: ClienteWeekly) -> list[dict]:
    """
    Tickets activos (no terminales) del proyecto del cliente.
    Respeta regla I+D: flat mode = solo project_id directo.
    """
    if cliente.op_project_id is None:
        return []

    terminal_ids = ",".join(str(s) for s in OP_STATUS_TERMINAL_IDS)

    if cliente.op_query_mode == "flat":
        # I+D: solo project_id = 251 directo
        sql = f"""
            SELECT wp.id, wp.subject, s.name as status, s.id as status_id,
                   t.name as type,
                   u.firstname || ' ' || u.lastname as assignee,
                   wp.created_at, wp.updated_at,
                   p.name as project_name
            FROM work_packages wp
            JOIN statuses s ON s.id = wp.status_id
            JOIN projects p ON p.id = wp.project_id
            LEFT JOIN types t ON t.id = wp.type_id
            LEFT JOIN users u ON u.id = wp.assigned_to_id
            WHERE wp.project_id = %s
            AND p.active = true
            AND s.id NOT IN ({terminal_ids})
            ORDER BY wp.updated_at DESC
        """
        return _query(sql, (cliente.op_project_id,))
    else:
        # Tree mode: parent + subproyectos
        sql = f"""
            SELECT wp.id, wp.subject, s.name as status, s.id as status_id,
                   t.name as type,
                   u.firstname || ' ' || u.lastname as assignee,
                   wp.created_at, wp.updated_at,
                   p.name as project_name
            FROM work_packages wp
            JOIN statuses s ON s.id = wp.status_id
            JOIN projects p ON p.id = wp.project_id
            LEFT JOIN types t ON t.id = wp.type_id
            LEFT JOIN users u ON u.id = wp.assigned_to_id
            WHERE (p.id = %s OR p.parent_id = %s)
            AND p.active = true
            AND s.id NOT IN ({terminal_ids})
            ORDER BY wp.updated_at DESC
        """
        return _query(sql, (cliente.op_project_id, cliente.op_project_id))


def get_tickets_por_status(cliente: ClienteWeekly) -> dict[str, int]:
    """Cuenta tickets agrupados por status."""
    tickets = get_tickets_abiertos(cliente)
    counts: dict[str, int] = {}
    for t in tickets:
        status = t["status"]
        counts[status] = counts.get(status, 0) + 1
    return counts


def get_horas_periodo(cliente: ClienteWeekly, desde: datetime, hasta: datetime) -> list[dict]:
    """
    Horas registradas en el proyecto durante un período.
    """
    if cliente.op_project_id is None:
        return []

    if cliente.op_query_mode == "flat":
        sql = """
            SELECT u.firstname || ' ' || u.lastname as usuario,
                   SUM(te.hours) as horas,
                   p.name as project_name
            FROM time_entries te
            JOIN users u ON u.id = te.user_id
            JOIN projects p ON p.id = te.project_id
            WHERE te.project_id = %s
            AND te.spent_on BETWEEN %s AND %s
            GROUP BY u.firstname, u.lastname, p.name
            ORDER BY horas DESC
        """
        return _query(sql, (cliente.op_project_id, desde.date(), hasta.date()))
    else:
        sql = """
            SELECT u.firstname || ' ' || u.lastname as usuario,
                   SUM(te.hours) as horas,
                   p.name as project_name
            FROM time_entries te
            JOIN users u ON u.id = te.user_id
            JOIN projects p ON p.id = te.project_id
            WHERE (p.id = %s OR p.parent_id = %s)
            AND te.spent_on BETWEEN %s AND %s
            GROUP BY u.firstname, u.lastname, p.name
            ORDER BY horas DESC
        """
        return _query(sql, (cliente.op_project_id, cliente.op_project_id, desde.date(), hasta.date()))


def get_tickets_sin_movimiento(cliente: ClienteWeekly, dias: int = 30) -> list[dict]:
    """Tickets activos sin actualización en N días."""
    if cliente.op_project_id is None:
        return []

    terminal_ids = ",".join(str(s) for s in OP_STATUS_TERMINAL_IDS)

    if cliente.op_query_mode == "flat":
        where_project = "wp.project_id = %s"
        params = (cliente.op_project_id, dias)
    else:
        where_project = "(p.id = %s OR p.parent_id = %s)"
        params = (cliente.op_project_id, cliente.op_project_id, dias)

    sql = f"""
        SELECT wp.id, wp.subject, s.name as status,
               u.firstname || ' ' || u.lastname as assignee,
               wp.updated_at,
               EXTRACT(DAY FROM NOW() - wp.updated_at)::int as dias_sin_movimiento
        FROM work_packages wp
        JOIN statuses s ON s.id = wp.status_id
        JOIN projects p ON p.id = wp.project_id
        LEFT JOIN users u ON u.id = wp.assigned_to_id
        WHERE {where_project}
        AND p.active = true
        AND s.id NOT IN ({terminal_ids})
        AND wp.updated_at < NOW() - INTERVAL '%s days'
        ORDER BY wp.updated_at ASC
    """
    return _query(sql, params)
