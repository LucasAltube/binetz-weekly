"""
Autenticación OAuth2 para Microsoft Graph API.

Soporta dos modos:
  1. Client Credentials (app-only) — si CLIENT_SECRET está configurado.
     Sin interacción del usuario. Escalable para bots y despliegues.
     Requiere permisos Application en Azure AD (admin consent).

  2. Device Code Flow (delegado) — fallback si no hay CLIENT_SECRET o falla.
     Interactivo solo la primera vez. El refresh token dura 90 días.
     Cachea token en .token_cache.json para renovación silenciosa.

El modo activo se expone en AUTH_MODE ('app' | 'delegated') para que
graph.py sepa si usar /me/ o /users/{upn}/.
"""

import json
import os
import sys
from pathlib import Path

import msal
from dotenv import load_dotenv

load_dotenv()

_default_cache = Path(__file__).parent / ".token_cache.json"
TOKEN_CACHE_FILE = Path(os.getenv("TOKEN_CACHE_PATH", str(_default_cache)))

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET", None)
TENANT_ID = os.getenv("TENANT_ID")
FORCE_DELEGATED = os.getenv("FORCE_DELEGATED", "false").lower() == "true"
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"

# Scopes para delegated (Device Code)
DELEGATED_SCOPES = [
    "Calendars.Read",
    "Chat.ReadWrite",
    "OnlineMeetings.Read",
    "OnlineMeetingTranscript.Read.All",
]

# Scope para app-only (Client Credentials)
APP_SCOPE = ["https://graph.microsoft.com/.default"]

# Modo de auth activo — se actualiza en get_token()
AUTH_MODE: str = "unknown"


# ── Client Credentials (app-only) ───────────────────────────

def get_app_token() -> str:
    """
    Client Credentials flow: token de app sin interacción de usuario.
    Requiere CLIENT_SECRET y permisos Application en Azure AD.
    Escalable: funciona en cualquier máquina sin setup previo.
    """
    if not CLIENT_SECRET:
        raise RuntimeError("CLIENT_SECRET no configurado en .env")

    app = msal.ConfidentialClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        client_credential=CLIENT_SECRET,
    )
    result = app.acquire_token_for_client(scopes=APP_SCOPE)
    if "access_token" not in result:
        raise RuntimeError(
            f"Client Credentials falló: {result.get('error_description', result)}"
        )
    return result["access_token"]


# ── Device Code Flow (delegado) ──────────────────────────────

def _build_cache() -> msal.SerializableTokenCache:
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_FILE.exists():
        cache.deserialize(TOKEN_CACHE_FILE.read_text())
    return cache


def _save_cache(cache: msal.SerializableTokenCache) -> None:
    if cache.has_state_changed:
        TOKEN_CACHE_FILE.write_text(cache.serialize())


def _build_public_app(cache: msal.SerializableTokenCache) -> msal.PublicClientApplication:
    return msal.PublicClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        token_cache=cache,
    )


def get_delegated_token() -> str:
    """
    Device Code Flow: token delegado del usuario.
    Interactivo solo la primera vez; luego usa refresh token (90 días).
    """
    cache = _build_cache()
    app = _build_public_app(cache)

    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(DELEGATED_SCOPES, account=accounts[0])
        if result and "access_token" in result:
            _save_cache(cache)
            return result["access_token"]

    # Fallback interactivo — solo primera vez o si el refresh token expiró
    flow = app.initiate_device_flow(scopes=DELEGATED_SCOPES)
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


# ── Punto de entrada principal ───────────────────────────────

def get_token() -> str:
    """
    Obtiene un access token válido para Graph API.

    Estrategia:
      1. Si CLIENT_SECRET está configurado → intenta Client Credentials (app-only).
         Sin interacción, escalable para deployment.
      2. Si falla o no hay CLIENT_SECRET → Device Code Flow (delegado).
         Interactivo solo la primera vez; refresh token cachéado.
    """
    global AUTH_MODE

    if CLIENT_SECRET and not FORCE_DELEGATED:
        try:
            token = get_app_token()
            AUTH_MODE = "app"
            return token
        except Exception as e:
            # App permissions no configuradas en Azure AD → fallback a delegado
            import logging
            logging.getLogger(__name__).warning(
                f"Client Credentials falló ({e}), usando Device Code Flow"
            )

    token = get_delegated_token()
    AUTH_MODE = "delegated"
    return token


if __name__ == "__main__":
    if "--verify" in sys.argv:
        # Verificación no-interactiva: sale 0 si hay token válido, 1 si no
        cache = _build_cache()
        app = _build_public_app(cache)
        accounts = app.get_accounts()
        if not accounts:
            print("ERROR: No hay cuentas en el cache de token. Re-autenticar con: python auth.py", file=sys.stderr)
            sys.exit(1)
        result = app.acquire_token_silent(DELEGATED_SCOPES, account=accounts[0])
        if result and "access_token" in result:
            print(f"Token válido. Modo: delegated. Cache: {TOKEN_CACHE_FILE}")
            sys.exit(0)
        else:
            print(f"ERROR: Token expirado o inválido. Re-autenticar con: python auth.py", file=sys.stderr)
            sys.exit(1)
    else:
        # Modo interactivo: autenticar y verificar (comportamiento original)
        token = get_token()
        print(f"Token obtenido OK ({len(token)} chars)")
        print(f"Modo: {AUTH_MODE}")
        if AUTH_MODE == "delegated":
            print("Cache guardado en:", TOKEN_CACHE_FILE)
