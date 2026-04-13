"""
Autenticación OAuth2 delegada con MSAL para Microsoft Graph API.

Usa Device Code Flow para el primer login, luego mantiene el refresh token
en un archivo local (.token_cache.json) para renovación automática sin intervención.

El bot corre diario a las 18h → el refresh token (90 días de vida) nunca expira.
"""

import json
import os
import sys
from pathlib import Path

import msal
from dotenv import load_dotenv

load_dotenv()

TOKEN_CACHE_FILE = Path(__file__).parent / ".token_cache.json"

CLIENT_ID = os.getenv("MS365_CLIENT_ID")
CLIENT_SECRET = os.getenv("MS365_CLIENT_SECRET", None)  # opcional para public client
TENANT_ID = os.getenv("MS365_TENANT_ID")
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

SCOPES = [
    "Calendars.Read",
    "Chat.ReadWrite",
    "OnlineMeetings.Read",
    "OnlineMeetingTranscript.Read.All",
]


def _build_cache() -> msal.SerializableTokenCache:
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text())
    return cache


def _save_cache(cache: msal.SerializableTokenCache) -> None:
    if cache.has_state_changed:
        TOKEN_CACHE_FILE.write_text(cache.serialize())


def _build_app(cache: msal.SerializableTokenCache) -> msal.PublicClientApplication:
    return msal.PublicClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        token_cache=cache,
    )


def get_token() -> str:
    """
    Devuelve un access token válido para Graph API.
    Si hay refresh token en cache, lo usa (silencioso).
    Si no hay cache o expiró, lanza Device Code Flow interactivo (solo la primera vez).
    """
    cache = _build_cache()
    app = _build_app(cache)

    # Intentar silencioso con cuentas existentes
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            _save_cache(cache)
            return result["access_token"]

    # Fallback: Device Code Flow (interactivo, solo primera vez o si expira)
    flow = app.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        raise RuntimeError(f"Device Code Flow falló: {flow.get('error_description', flow)}")

    print("\n" + "=" * 60)
    print("AUTENTICACIÓN REQUERIDA")
    print(f"Abrí https://microsoft.com/devicelogin")
    print(f"Ingresá el código: {flow['user_code']}")
    print("=" * 60 + "\n")

    result = app.acquire_token_by_device_flow(flow)
    if "access_token" not in result:
        raise RuntimeError(f"Error al obtener token: {result.get('error_description', result)}")

    _save_cache(cache)
    return result["access_token"]


if __name__ == "__main__":
    # Modo standalone: autenticar y verificar
    token = get_token()
    print(f"Token obtenido OK ({len(token)} chars)")
    print("Cache guardado en:", TOKEN_CACHE_FILE)
