"""
Cliente de Microsoft Graph API.

Maneja: calendario, chats de reuniones, online meetings, transcripts VTT.
Descarga VTT completo (sin truncamiento) via requests directo.
Incluye reintentos automáticos (3 intentos por llamada).

Auth dual:
  - app-only (Client Credentials): usa /users/{upn}/ en lugar de /me/
  - delegated (Device Code): usa /me/ (comportamiento original)
"""

import logging
import os
import time
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import quote

import requests
from dotenv import load_dotenv

load_dotenv()

import auth as _auth
from auth import get_token
from config import GRAPH_BASE

# UPN del usuario propietario de calendarios / meetings
# Requerido cuando el bot corre en modo app-only (Client Credentials)
USER_UPN = os.getenv("USER_UPN", "")
USER_ID = os.getenv("USER_ID", "")


def _me(path: str) -> str:
    """
    Resuelve el prefijo /me/ según el modo de autenticación activo.

    - delegated → /me/  (el token ya identifica al usuario)
    - app-only  → /users/{upn}/  (el token es de la app, debe especificar usuario)

    Llama a get_token() para asegurar que AUTH_MODE esté actualizado antes
    de resolver la ruta.
    """
    # Trigger token resolution para que AUTH_MODE quede actualizado
    # (get_token() es idempotente — MSAL cachea internamente)
    _auth.get_token()

    if _auth.AUTH_MODE == "app":
        if not USER_UPN:
            raise RuntimeError(
                "Modo app-only activo pero USER_UPN no está configurado en .env"
            )
        return path.replace("/me/", f"/users/{USER_UPN}/", 1)
    return path

logger = logging.getLogger(__name__)

MAX_RETRIES = 3

# Cache del user ID del usuario autenticado (se resuelve una sola vez por ejecución)
_MY_USER_ID: Optional[str] = None


def get_me() -> dict:
    """Obtiene el perfil del usuario autenticado (/me). Solo funciona en modo delegado."""
    return graph_get("/me")


def _get_my_user_id() -> Optional[str]:
    """
    Obtiene y cachea el Azure AD user ID del usuario autenticado.
    Retorna None en modo app-only o si falla (fallback a matching por contenido).
    """
    global _MY_USER_ID
    if _MY_USER_ID is None:
        try:
            me = get_me()
            _MY_USER_ID = me.get("id")
        except Exception:
            pass  # app-only o error: fallback a content-only matching
    return _MY_USER_ID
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
    if resp.status_code == 204 or not resp.content:
        return {}
    return resp.json()


# ── Calendario ──────────────────────────────────────────────

def get_calendar_view(start: datetime, end: datetime) -> list[dict]:
    """Obtiene eventos del calendario en un rango de fechas."""
    params = {
        "startDateTime": start.isoformat(),
        "endDateTime": end.isoformat(),
        "$top": "100",
    }
    data = graph_get(_me("/me/calendarView"), params=params)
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
    data = graph_get(_me(f"/me/onlineMeetings?$filter=joinWebUrl eq '{join_url}'"))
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

    PRE-03: Usa el Azure AD user ID del usuario autenticado cuando está disponible.
    Fallback a displayName si no hay user ID (app-only o error al obtener /me).
    """
    my_id = _get_my_user_id()
    for msg in messages:
        body = msg.get("body", {}).get("content", "")
        if not ("Post Weekly" in body or "SECCIÓN 1" in body or "📋" in body):
            continue
        sender = msg.get("from") or {}
        user = sender.get("user") or {}
        if my_id:
            if user.get("id") == my_id:
                return msg
        else:
            # Fallback: displayName (frágil si el nombre cambia)
            if user.get("displayName") == bot_name:
                return msg
    return None


def find_existing_previa(messages: list[dict], bot_name: str = "Lucas Altube", since: Optional[datetime] = None) -> Optional[dict]:
    """
    Busca mensaje de PREVIA existente para hacer PATCH.

    PRE-03: Usa el Azure AD user ID del usuario autenticado cuando está disponible.
    Fallback a displayName si no hay user ID.

    since: si se especifica, solo considera mensajes creados a partir de esa fecha (UTC).
           Usar el lunes de la semana actual para evitar parchear previas de semanas anteriores.
    """
    import pytz
    my_id = _get_my_user_id()

    if since is not None and since.tzinfo is None:
        since = pytz.utc.localize(since)

    for msg in messages:
        body = msg.get("body", {}).get("content", "")
        if "Previa Weekly" not in body:
            continue
        sender = msg.get("from") or {}
        user = sender.get("user") or {}
        if my_id:
            if user.get("id") != my_id:
                continue
        else:
            if user.get("displayName") != bot_name:
                continue
        if since is not None:
            created_str = msg.get("createdDateTime", "")
            try:
                created = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                if created.tzinfo is None:
                    created = pytz.utc.localize(created)
                if created < since:
                    continue
            except Exception:
                continue
        return msg
    return None


def find_post_this_week(messages: list[dict], lunes: datetime) -> Optional[dict]:
    """
    POST-06: Busca un POST ya publicado en la semana actual (lunes–viernes).
    Usado para idempotencia — evitar duplicar si el cron corre varias veces.

    lunes: datetime con tzinfo del inicio de la semana.
    """
    import pytz
    if lunes.tzinfo is None:
        lunes = pytz.utc.localize(lunes)
    lunes_utc = lunes.astimezone(pytz.utc)
    viernes_utc = lunes_utc + timedelta(days=5)  # exclusivo: hasta sábado 00:00

    my_id = _get_my_user_id()

    for msg in messages:
        body = msg.get("body", {}).get("content", "")
        if not ("Post Weekly" in body or "SECCIÓN 1" in body or "📋" in body):
            continue

        if my_id:
            sender_id = (msg.get("from") or {}).get("user", {}).get("id", "")
            if sender_id != my_id:
                continue

        created_str = msg.get("createdDateTime", "")
        if not created_str:
            continue
        try:
            created = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
            if lunes_utc <= created < viernes_utc:
                return msg
        except Exception:
            continue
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


def delete_message(thread_id: str, message_id: str) -> bool:
    """
    Soft-delete de un mensaje en el chat (requiere Chat.ReadWrite delegado).
    Retorna True si el delete fue exitoso (204), False en cualquier otro caso.
    """
    resp = _request("DELETE", f"{GRAPH_BASE}/chats/{thread_id}/messages/{message_id}")
    return resp.status_code == 204


# ── Transcripts VTT ─────────────────────────────────────────

def get_transcripts(meeting_id: str) -> list[dict]:
    """Lista transcripts disponibles para un online meeting."""
    data = graph_get(_me(f"/me/onlineMeetings/{meeting_id}/transcripts"))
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
    Funciona en ambos modos (delegated y app-only).
    """
    base_path = _me(f"/me/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content")
    url = f"{GRAPH_BASE}{base_path}"
    resp = _request("GET", url, params={"$format": "text/vtt"})
    resp.raise_for_status()
    return resp.text
