"""
Cliente de Microsoft Graph API.

Maneja: calendario, chats de reuniones, online meetings, transcripts VTT.
Descarga VTT completo (sin truncamiento) via requests directo.
Incluye reintentos automáticos (3 intentos por llamada).
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import quote

import requests

from auth import get_token
from config import GRAPH_BASE

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_DELAY = 2  # segundos entre reintentos


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {get_token()}",
        "Content-Type": "application/json",
    }


def _request(method: str, url: str, retries: int = MAX_RETRIES, **kwargs) -> requests.Response:
    """Request con reintentos automáticos para errores de conexión."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.request(method, url, headers=_headers(), timeout=30, **kwargs)
            if resp.status_code == 429:  # throttled
                wait = int(resp.headers.get("Retry-After", 10))
                logger.warning(f"Throttled, esperando {wait}s...")
                time.sleep(wait)
                continue
            return resp
        except requests.ConnectionError as e:
            if attempt < retries:
                logger.warning(f"Conexión fallida (intento {attempt}/{retries}): {e}")
                time.sleep(RETRY_DELAY * attempt)
            else:
                raise
    raise RuntimeError(f"Agotados {retries} reintentos para {url}")


def graph_get(endpoint: str, params: dict = None) -> dict:
    """GET genérico a Graph API, devuelve JSON."""
    resp = _request("GET", f"{GRAPH_BASE}{endpoint}", params=params)
    resp.raise_for_status()
    return resp.json()


def graph_post(endpoint: str, json_body: dict) -> dict:
    resp = _request("POST", f"{GRAPH_BASE}{endpoint}", json=json_body)
    resp.raise_for_status()
    return resp.json()


def graph_patch(endpoint: str, json_body: dict) -> dict:
    resp = _request("PATCH", f"{GRAPH_BASE}{endpoint}", json=json_body)
    resp.raise_for_status()
    return resp.json()


# ── Calendario ──────────────────────────────────────────────

def get_calendar_view(start: datetime, end: datetime) -> list[dict]:
    """Obtiene eventos del calendario en un rango de fechas."""
    params = {
        "startDateTime": start.isoformat(),
        "endDateTime": end.isoformat(),
        "$top": "100",
    }
    data = graph_get("/me/calendarView", params=params)
    return data.get("value", [])


def find_event_by_subject(events: list[dict], subject: str) -> Optional[dict]:
    """Busca un evento por subject exacto (case-insensitive)."""
    for ev in events:
        if ev.get("subject", "").strip().lower() == subject.strip().lower():
            return ev
    return None


# ── Online Meetings ─────────────────────────────────────────

def resolve_meeting_id(join_url: str) -> Optional[dict]:
    """Resuelve un onlineMeeting a partir de su joinWebUrl."""
    encoded = quote(join_url, safe="")
    data = graph_get(f"/me/onlineMeetings?$filter=joinWebUrl eq '{join_url}'")
    meetings = data.get("value", [])
    return meetings[0] if meetings else None


# ── Chat / Mensajes ─────────────────────────────────────────

def get_chat_messages(thread_id: str, top: int = 50) -> list[dict]:
    """Lee los últimos mensajes de un chat de reunión."""
    data = graph_get(f"/chats/{thread_id}/messages", params={"$top": str(top)})
    return data.get("value", [])


def find_last_post(messages: list[dict], bot_name: str = "Lucas Altube") -> Optional[dict]:
    """
    Busca el último mensaje de weekly POST publicado por el bot.
    Busca por displayName del autor y contenido con 'Post Weekly' o 'Weekly Interna'.
    """
    for msg in messages:
        sender = msg.get("from", {}).get("user", {}).get("displayName", "")
        body = msg.get("body", {}).get("content", "")
        if sender == bot_name and ("Post Weekly" in body or "SECCIÓN 1" in body or "📋" in body):
            return msg
    return None


def find_existing_previa(messages: list[dict], bot_name: str = "Lucas Altube") -> Optional[dict]:
    """
    Busca mensaje de PREVIA existente para hacer PATCH.
    """
    for msg in messages:
        sender = msg.get("from", {}).get("user", {}).get("displayName", "")
        body = msg.get("body", {}).get("content", "")
        if sender == bot_name and "Previa Weekly" in body:
            return msg
    return None


def post_message(thread_id: str, content_html: str) -> dict:
    """Publica un mensaje nuevo en el chat."""
    body = {
        "body": {
            "contentType": "html",
            "content": content_html,
        }
    }
    return graph_post(f"/chats/{thread_id}/messages", body)


def patch_message(thread_id: str, message_id: str, content_html: str) -> dict:
    """Edita un mensaje existente en el chat."""
    body = {
        "body": {
            "contentType": "html",
            "content": content_html,
        }
    }
    return graph_patch(f"/chats/{thread_id}/messages/{message_id}", body)


# ── Transcripts VTT ─────────────────────────────────────────

def get_transcripts(meeting_id: str) -> list[dict]:
    """Lista transcripts disponibles para un online meeting."""
    data = graph_get(f"/me/onlineMeetings/{meeting_id}/transcripts")
    return data.get("value", [])


def find_transcript_for_date(transcripts: list[dict], target_date: datetime) -> Optional[dict]:
    """
    De múltiples transcripts (reunión recurrente), selecciona el más cercano
    a la fecha del evento. NO el más reciente.
    """
    if not transcripts:
        return None

    best = None
    best_delta = None
    for t in transcripts:
        created = datetime.fromisoformat(t["createdDateTime"].replace("Z", "+00:00"))
        delta = abs((created - target_date).total_seconds())
        if best_delta is None or delta < best_delta:
            best = t
            best_delta = delta

    return best


def download_vtt(meeting_id: str, transcript_id: str) -> str:
    """
    Descarga el VTT COMPLETO de un transcript.
    Esto va directo a Graph API con requests — sin proxy MCP, sin truncamiento.
    """
    url = f"{GRAPH_BASE}/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content"
    resp = _request("GET", url, params={"$format": "text/vtt"})
    resp.raise_for_status()
    return resp.text
