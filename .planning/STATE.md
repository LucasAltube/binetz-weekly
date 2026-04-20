---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: in_progress
last_updated: "2026-04-20T12:16:00.000Z"
progress:
  total_phases: 3
  completed_phases: 1
  total_plans: 2
  completed_plans: 2
---

# Project State: Clientes Weekly Bot

## Current Phase

Phase 02 — robustness (pending planning)

## Status

Phase 01 COMPLETA ✅ — Phase 02 pendiente planificación

## Project Reference

See: `.planning/PROJECT.md`

**Core value:** Bot 100% autónomo sin intervención manual para todos los clientes
**Current focus:** Phase 02 — robustness

## Progress Bar

```
Phase 0 [✓] → Phase 1 [✓] → Phase 2 [ ] → Phase 3 [ ]
                                  ↑ HERE
```

## Completed Phases

### Phase 1 — Critical Path to Autonomy (completada 2026-04-20)

- AUTH-02: Token cache persiste en `.token_cache.json` (90 días)
- AUTH-03: `auth.py --verify` retorna exit 0/1 para cron no-interactivo
- POST-04: VTT 106K chars descargados, transcripts E2E validados en GF
- OP-02: binid con `op_query_mode=flat` genera PREVIA sin errores

**Brownfield (Phase 0):**
- AUTH-01, MODE-01, PRE-01, PRE-02, POST-01, POST-02, POST-03, OP-01

### Adelantos de Phase 2 (commiteados junto con Phase 1)

- PRE-03: `find_last_post` usa Azure AD user ID (no displayName hardcodeado)
- POST-05: Banner ⚠️ prominente en POST sin transcript
- POST-06: `find_post_this_week()` — idempotencia, no duplica si cron corre 2 veces
- MODE-02: `fecha_reunion` desde evento real de calendario (no hardcoded 17:00)

## Accumulated Context

### Key Decisions

| Decision | Status |
|----------|--------|
| SQL directo a OP (psycopg2) — nunca API REST | ✓ Locked |
| requests directo para VTT — nunca graph_call | ✓ Locked |
| Chunking map-reduce paralelo (4 threads) | ✓ Locked |
| Templates HTML sin CSS (Teams subset) | ✓ Locked |
| Auth delegada Device Code Flow (FORCE_DELEGATED=true) | ✓ Validado en producción |
| Allow public client flows en Azure AD requerido | ✓ Habilitado por Diego |
| find_last_post por Azure AD user ID | ✓ Implementado (PRE-03) |
| fecha_reunion desde evento de calendario | ✓ Implementado (MODE-02) |
| TOKEN_CACHE_FILE configurable via TOKEN_CACHE_PATH env | ✓ Locked |
| --verify usa exit codes para integración shell no-interactiva | ✓ Locked |

### Active Constraints

- No CSS en Teams — solo: `<b>`, `<i>`, `<br>`, `<ul>/<li>`, `<h1>-<h3>`, `<pre>`, `<hr>`
- VTT siempre con `requests` directo + bearer token (graph_call trunca a ~2000 chars)
- OP siempre psycopg2 SQL directo
- Cron 18h ARG (UTC-3), lun-vie — sin prompts interactivos
- FORCE_DELEGATED=true (Application Access Policy no configurada en el tenant)

### Clientes activos

- Lunes: `ib`, `cot`, `jan`
- Martes: `jdt`, `cab`
- Miércoles: `fra`, `voy`, `rip`, `binid` (op_query_mode=flat)
- Jueves: `gf`

## Next Action

Planificar Phase 2: `/gsd-plan-phase 2`

Phase 2 requirements restantes (MODE-02, PRE-03, POST-05, POST-06 ya están implementados):
- Verificar cobertura completa de Phase 2 o declarar Phase 2 completa

---
*Initialized: 2026-04-18*
*Last updated: 2026-04-20 (Phase 1 complete, Phase 2 adelantos commiteados)*
