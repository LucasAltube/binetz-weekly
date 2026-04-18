# Clientes Weekly Bot

## What This Is

Bot Python que corre vía cron y publica automáticamente en Teams dos tipos de mensajes por cliente: una **PREVIA** (agenda sugerida con contexto de OpenProject antes de la reunión semanal) y un **POST** (resumen estructurado de la reunión con accionables y cambios OP sugeridos, generado a partir del transcript VTT). Cubre 10 clientes activos de Binetz, cada uno con su día de reunión configurado.

## Core Value

El bot debe funcionar de forma 100% autónoma sin intervención manual: detectar el modo correcto, bajar el transcript, analizar con LLM, y publicar en Teams — para todos los clientes, todos los lunes a viernes a las 18h ARG.

## Requirements

### Validated

- ✓ Auth delegada con Device Code Flow y cache 90 días — Phase 0 (brownfield)
- ✓ Queries OpenProject vía SQL directo (psycopg2): tickets, horas, sin movimiento — Phase 0
- ✓ Post/PATCH en Teams (idempotente en PREVIA) — Phase 0
- ✓ Templates PREVIA y POST generan HTML válido para Teams — Phase 0
- ✓ Chunking LLM map-reduce paralelo para VTT > 80K chars — Phase 0
- ✓ Bug fix: `graph_call` VTT truncamiento — usa requests directo — Phase 0
- ✓ Bug fix: `msg.get("from")` null safety en graph.py — Phase 0

### Active

- [ ] Transcripts procesados end-to-end (Application Access Policy validada)
- [ ] `find_last_post` robusto — no depende de displayName hardcodeado
- [ ] `fecha_reunion` dinámica — usa hora real del evento de calendario (no hardcoded 17:00)
- [ ] Modo degradado limpio cuando no hay transcript disponible
- [ ] POST idempotente — no duplicar si ya existe post de la misma semana
- [ ] Deployment autónomo — cron en servidor sin auth interactiva
- [ ] Tests unitarios: templates, parsing VTT, chunking LLM
- [ ] Skill MCP sincronizado con el código

### Out of Scope

- API REST de OpenProject — usar SQL directo (psycopg2) siempre, la API no tiene la granularidad necesaria
- CSS en mensajes Teams — solo tags HTML permitidos: `<b>`, `<i>`, `<br>`, `<ul>/<li>`, `<h1>-<h3>`, `<pre>`, `<hr>`
- Notificaciones push o webhooks entrantes — el bot es outbound solamente
- UI de administración — configuración vía `config.py` directamente
- Multi-tenant / multi-empresa — scope es solo clientes Binetz

## Context

**Stack:** Python 3.11, Microsoft Graph API (auth dual: Client Credentials app-only + Device Code Flow delegado con cache 90d), OpenProject SQL directo via psycopg2, LiteLLM proxy Binetz (OpenAI-compatible), Teams HTML posting/PATCH.

**Clientes activos** (config.py):
- Lunes: `ib`, `cot`, `jan`
- Martes: `jdt`, `cab`
- Miércoles: `fra`, `voy`, `rip`, `binid` (op_query_mode=flat)
- Jueves: `gf`

**Detección de modo:** `bot.py` compara `cliente.dia` vs weekday actual. Si la reunión no ocurrió aún → PREVIA. Si ya pasó → POST.

**Constraint crítico VTT:** Graph API trunca transcripts a ~2000 chars cuando se usa graph_call del MCP. Siempre usar `requests` directo con bearer token. El endpoint es `onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content`.

**Application Access Policy:** Configurada en Azure AD para `OnlineMeetingTranscript.Read.All`, pero sin validación end-to-end todavía.

**Módulos principales:**
- `bot.py` — CLI y loop principal por cliente
- `config.py` — dataclass CLIENTES con todos los clientes
- `templates.py` — `render_previa()`, `render_post()`
- `llm.py` — `analizar_transcript()`, chunking map-reduce
- `graph.py` — Graph API client, `download_vtt()`, post/patch Teams
- `auth.py` — OAuth2 dual-mode
- `openproject.py` — SQL queries a PostgreSQL

## Constraints

- **Tech Stack**: Python 3.11 — no cambiar runtime, el servidor de deploy ya lo tiene
- **Teams HTML**: Solo subset de tags permitidos — `<b>`, `<i>`, `<br>`, `<ul>/<li>`, `<h1>-<h3>`, `<pre>`, `<hr>` — sin CSS, sin `<div>`, sin atributos de estilo
- **OP queries**: Siempre psycopg2 SQL directo — nunca API REST OP (granularidad insuficiente)
- **VTT download**: Siempre `requests` directo — nunca `graph_call` del MCP (trunca a 2000 chars)
- **Auth**: Device Code Flow con cache 90d — no puede haber prompts interactivos en cron
- **Cron**: 18h hora Argentina (UTC-3), lunes a viernes

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Auth dual-mode (app-only + delegada) | App-only no puede leer transcripts (requiere Application Access Policy), delegada sí | — Pending validación completa |
| SQL directo a OP (no API REST) | API REST no expone horas por semana con el nivel de detalle necesario | ✓ Good |
| Chunking map-reduce paralelo (4 threads) | VTT puede superar 80K chars, LLM tiene context limit | ✓ Good |
| requests directo para VTT (no graph_call MCP) | graph_call trunca response a ~2000 chars | ✓ Good |
| Templates HTML sin CSS | Teams solo renderiza subset de HTML — CSS ignorado silenciosamente | ✓ Good |
| `find_last_post` por displayName | Solución inicial rápida — frágil si cambia el nombre del usuario | ⚠️ Revisit |
| `fecha_reunion` hardcoded a 17:00 | Placeholder temporal | ⚠️ Revisit |

---
*Last updated: 2026-04-18 after GSD new-project init (brownfield)*
