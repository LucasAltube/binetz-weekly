# Clientes Weekly Bot — AGENTS.md

## Project Context

Bot Python que publica PREVIA y POST en Teams para 10 clientes de Binetz.
Corre vía cron a las 18h ARG (lunes a viernes).

Planning: `.planning/`
State: `.planning/STATE.md`

## Key Files

| File | Purpose |
|------|---------|
| `bot.py` | CLI principal, loop por cliente, detección PREVIA/POST |
| `config.py` | Dataclass CLIENTES — todos los clientes, días, IDs |
| `templates.py` | `render_previa()`, `render_post()` — HTML para Teams |
| `llm.py` | `analizar_transcript()`, chunking map-reduce paralelo |
| `graph.py` | Graph API client, `download_vtt()`, post/patch Teams |
| `auth.py` | OAuth2 dual-mode (Client Credentials + Device Code Flow) |
| `openproject.py` | SQL queries a PostgreSQL vía psycopg2 |
| `prompts.py` | Prompts LLM para análisis de transcripts |

## Hard Constraints

1. **Teams HTML**: Solo `<b>`, `<i>`, `<br>`, `<ul>/<li>`, `<h1>-<h3>`, `<pre>`, `<hr>`. Sin CSS, sin `<div>`.
2. **VTT download**: Siempre `requests` directo con bearer token. NUNCA `graph_call` del MCP (trunca a ~2000 chars).
3. **OpenProject**: Siempre SQL directo (psycopg2). NUNCA API REST OP.
4. **Auth**: Device Code Flow con cache 90d. No puede haber prompts interactivos.
5. **Modo**: PREVIA si reunión no ocurrió, POST si ya pasó. Detectado por `cliente.dia` vs weekday.

## Workflow

```
/gsd-plan-phase N    # planificar fase
/gsd-quick           # tarea puntual con commit atómico
/gsd-resume-work     # retomar sesión anterior
/gsd-progress        # ver estado actual
```

## Current State

Ver `.planning/STATE.md` para el estado actual y próximo paso.

**Fase actual:** Phase 0 — Brownfield completado, GSD inicializado.
**Próximo paso:** `/gsd-plan-phase 1`
