---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: in_progress
last_updated: "2026-04-18T21:00:00.000Z"
progress:
  total_phases: 3
  completed_phases: 0
  total_plans: 2
  completed_plans: 1
---

# Project State: Clientes Weekly Bot

## Current Phase

Phase 01 — critical-path (plan 01 complete, plan 02 pending)

## Status

Phase 01 in progress — 01-01-PLAN.md complete

## Project Reference

See: `.planning/PROJECT.md` (updated 2026-04-18)

**Core value:** Bot 100% autónomo sin intervención manual para todos los clientes
**Current focus:** Phase 01 — critical-path

## Progress Bar

```
Phase 0 [✓] → Phase 1 [1/2] → Phase 2 [ ] → Phase 3 [ ]
                    ↑ HERE
```

## Completed Phases

*(none — brownfield baseline)*

**Brownfield implemented (Phase 0):**

- AUTH-01: Device Code Flow + cache 90d
- MODE-01: PREVIA vs POST detection
- PRE-01, PRE-02: PREVIA generation + PATCH idempotente
- POST-01, POST-02, POST-03: POST generation, VTT via requests, chunking map-reduce
- OP-01: SQL queries to OpenProject

## Accumulated Context

### Key Decisions

| Decision | Status |
|----------|--------|
| SQL directo a OP (psycopg2) — nunca API REST | ✓ Locked |
| requests directo para VTT — nunca graph_call | ✓ Locked |
| Chunking map-reduce paralelo (4 threads) | ✓ Locked |
| Templates HTML sin CSS (Teams subset) | ✓ Locked |
| Auth dual-mode (app-only + delegada) | ⚠️ Pending validación Application Access Policy |
| find_last_post por displayName | ⚠️ Frágil — revisit en Phase 2 (PRE-03) |
| fecha_reunion hardcoded a 17:00 | ⚠️ Placeholder — revisit en Phase 2 (MODE-02) |
| TOKEN_CACHE_FILE configurable via TOKEN_CACHE_PATH env | ✓ Locked (01-01) |
| --verify usa exit codes para integración shell no-interactiva | ✓ Locked (01-01) |

### Active Constraints

- No CSS en Teams — solo: `<b>`, `<i>`, `<br>`, `<ul>/<li>`, `<h1>-<h3>`, `<pre>`, `<hr>`
- VTT siempre con `requests` directo + bearer token (graph_call trunca a ~2000 chars)
- OP siempre psycopg2 SQL directo
- Cron 18h ARG (UTC-3), lun-vie — sin prompts interactivos

### Clientes activos

- Lunes: `ib`, `cot`, `jan`
- Martes: `jdt`, `cab`
- Miércoles: `fra`, `voy`, `rip`, `binid` (op_query_mode=flat)
- Jueves: `gf`

## Performance Metrics

*(no data yet — bot not in autonomous production)*

## Blockers

- Application Access Policy (`OnlineMeetingTranscript.Read.All`) pendiente validación end-to-end → bloquea POST-04

## Next Action

Execute `01-02-PLAN.md` (Phase 01, Plan 02)

---
*Initialized: 2026-04-18*
*Last updated: 2026-04-18 (GSD brownfield init)*
