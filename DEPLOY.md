# Deploy Guide — Clientes Weekly Bot

## Requisitos de entorno

- Python 3.11 (no cambiar — el servidor de deploy ya lo tiene)
- Acceso a red desde el servidor hacia:
  - `https://graph.microsoft.com`
  - `https://login.microsoftonline.com`
  - `https://project.binetz.com` (OpenProject PostgreSQL)
  - `https://litellm.binetz.com` (LLM proxy)

## Variables de entorno (.env)

```env
# Azure AD App Registration
CLIENT_ID=<app-id>
TENANT_ID=<tenant-id>
CLIENT_SECRET=<secret>          # opcional — si no está, corre en modo delegado
FORCE_DELEGATED=true            # forzar Device Code Flow aunque haya CLIENT_SECRET
USER_UPN=lucas.altube@binetz.com  # requerido en modo app-only
USER_ID=<azure-ad-user-id>       # requerido en modo app-only

# Token cache
TOKEN_CACHE_PATH=.token_cache.json  # default — relativo al directorio del bot

# LiteLLM
LLM_API_KEY=<key>
LLM_BASE_URL=https://litellm.binetz.com/v1
LLM_MODEL=high-sonnet

# OpenProject DB
OP_DB_HOST=...
OP_DB_PORT=5432
OP_DB_NAME=...
OP_DB_USER=...
OP_DB_PASSWORD=...
```

## Primer arranque — Device Code Flow

El bot necesita un token delegado inicial para acceder a calendarios, chats y transcripts en nombre del usuario. El token se cachea por 90 días:

```bash
python3 bot.py --cliente gf --dry-run
# Sigue las instrucciones de Device Code (URL + código)
# El token queda en .token_cache.json
```

A partir de entonces el cron corre sin interacción. Antes de que expire el cache (90 días), renovar manualmente repitiendo este paso.

## Cron

```cron
0 21 * * 1-5  /usr/bin/python3 /opt/clientes-weekly/bot.py >> /var/log/clientes-weekly.log 2>&1
```

Corre a las 21:00 UTC = 18:00 ARG (UTC-3), de lunes a viernes.

---

## Permisos en Azure AD y Teams

### App Registration — Permisos delegados requeridos

Configurados en Azure Portal → App registrations → \<app\> → API permissions.
Todos son **Delegated** (actúan en nombre del usuario autenticado via Device Code):

| Permiso | Tipo | Para qué se usa | Admin consent |
|---------|------|-----------------|---------------|
| `Calendars.Read` | Delegated | Leer eventos de calendario para encontrar la reunión semanal y su hora real | No requerido |
| `Chat.ReadWrite` | Delegated | Leer mensajes del chat de reunión y publicar/parchear PREVIA y POST | No requerido |
| `OnlineMeetings.Read` | Delegated | Resolver `joinWebUrl` → `meetingId` para acceder a transcripts | No requerido |
| `OnlineMeetingTranscript.Read.All` | Delegated | Listar y descargar el VTT completo de la reunión | **Sí — requiere admin consent** |

> **WARNING — Monitorear:** `OnlineMeetingTranscript.Read.All` requirió que un Global Admin otorgue consent explícito en el tenant. Microsoft puede revocar o cambiar los requisitos de este permiso en actualizaciones de política. Si el bot empieza a fallar con `403 Forbidden` o `401 Unauthorized` al intentar acceder a transcripts, verificar primero que este permiso sigue con admin consent activo en Azure Portal → Enterprise applications → \<app\> → Permissions.

### Teams Admin Center — Políticas de reunión

Para que los transcripts existan y sean accesibles vía API, deben estar habilitadas las siguientes políticas en el Teams Admin Center (`admin.teams.microsoft.com`):

| Política | Configuración requerida | Dónde |
|----------|------------------------|-------|
| Transcripción de reuniones | **Activada** | Meeting policies → Recording & transcription → Allow transcription |
| Grabación en la nube | **Activada** | Meeting policies → Recording & transcription → Cloud recording |

> **WARNING — Monitorear:** Estas políticas pueden ser desactivadas accidentalmente por un admin del tenant o pueden cambiar de ubicación con actualizaciones del Teams Admin Center. Si el bot descarga VTTs vacíos o recibe 404 al listar transcripts, verificar que las políticas siguen activas. La política de transcripción aplica globalmente o por grupo de usuarios — verificar que la política activa cubre al usuario `lucas.altube@binetz.com`.

### Application Access Policy (modo app-only — pendiente de validación)

Para que el bot pueda correr sin usuario humano (modo app-only con Client Credentials), Microsoft requiere además una **Application Access Policy** configurada via PowerShell de Teams:

```powershell
# Requiere módulo MicrosoftTeams
New-CsApplicationAccessPolicy -Identity "WeeklyBotPolicy" `
    -AppIds "<CLIENT_ID>" `
    -Description "Acceso del bot de weeklys a transcripts"

Grant-CsApplicationAccessPolicy -PolicyName "WeeklyBotPolicy" `
    -Identity "<UPN-del-usuario>"  # ej: lucas.altube@binetz.com
```

> **WARNING — Estado actual:** La Application Access Policy fue configurada pero **no validada end-to-end**. El bot corre actualmente en modo **delegado** (Device Code Flow, `FORCE_DELEGATED=true`). Si se migra a modo app-only (Client Credentials), validar primero que la policy funciona antes de desactivar el Device Code Flow. Sin esta policy, el modo app-only recibe `403` al intentar leer transcripts aunque `OnlineMeetingTranscript.Read.All` esté otorgado como Application permission.

---

## Descarga de VTT — Constraint crítico

El bot **siempre** descarga el VTT usando `requests` directo con bearer token. **Nunca** usar `graph_call` del MCP ni ningún otro proxy HTTP.

**Motivo:** cualquier proxy intermedio que serialice la respuesta a JSON trunca el contenido del VTT a ~2000 caracteres (equivalente a ~2 minutos de reunión). El VTT real de una reunión de 1h pesa ~100KB. Ver `BUG-graph-call-truncamiento-vtt.md` para el análisis completo.

El código que implementa esto está en `graph.py → download_vtt()`. No modificar este método para que use otro cliente HTTP.

---

## Renovación del token delegado

El refresh token dura **90 días**. El bot renueva el access token silenciosamente mientras el refresh token sea válido.

Antes de que venza, correr manualmente en el servidor:

```bash
python3 bot.py --cliente gf --dry-run
```

Si el cache ya expiró, el bot loguea un error de auth y no publica nada. El cron no produce mensajes de error visibles en Teams — la falla es silenciosa. Configurar una alerta en el log o en el servidor de cron para detectar ejecuciones sin output.

> **WARNING — Monitorear:** Agregar una alerta que dispare si el bot no publicó nada en un día hábil con reuniones esperadas. El log estructurado (JSON por cliente) facilita esto — un día sin ningún `"resultado": "ok"` es señal de falla.
