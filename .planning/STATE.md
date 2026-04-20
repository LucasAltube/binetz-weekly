---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: complete
last_updated: "2026-04-20T17:00:00.000Z"
progress:
  total_phases: 3
  completed_phases: 3
  total_plans: 5
  completed_plans: 5
---

# Project State: Clientes Weekly Bot

## Current Phase

**MILESTONE v1.0 COMPLETO** ✅

## Status

Phase 01 COMPLETA ✅ — Phase 02 COMPLETA ✅ — Phase 03 COMPLETA ✅

## Project Reference

See: `.planning/PROJECT.md`

**Core value:** Bot 100% autónomo sin intervención manual para todos los clientes
**Current focus:** Milestone v1 alcanzado — producción

## Progress Bar

```
Phase 0 [✓] → Phase 1 [✓] → Phase 2 [✓] → Phase 3 [✓]
                                                 ✅ DONE
```

## Completed Phases

### Phase 3 — Quality & Observability (completada 2026-04-20)

- TEST-01: `tests/test_templates.py` — 12 tests para `render_previa()` y `render_post()`
- TEST-02: `tests/test_llm.py` — 6 tests para `_split_chunks()` (sin llamadas LLM)
- TEST-03: `tests/test_bot.py` — 7 tests para `_detect_mode()` (detección PREVIA/POST)
- OBS-01: `run()` emite `logger.info(json.dumps({ts, cliente, modo, resultado}))` por cliente
- SKILL-01: skill local `clientes-weekly` actualizado con 4 gaps: Teams HTML, user ID, post_degraded, post_ya_existe

**Verificación:** `pytest tests/` → 25/25 PASSED ✅

### Phase 2 — Robustness (completada 2026-04-20)

- PRE-03: `find_last_post` usa Azure AD user ID (no displayName hardcodeado)
- MODE-02: `fecha_reunion` desde evento real de calendario — binid: 20:00, gf: 17:00
- POST-05: Banner ⚠️ prominente en POST sin transcript + retorno `post_degraded`
- POST-06: `find_post_this_week()` — idempotencia, no duplica si cron corre 2 veces

**Verificación:** `binid --dry-run` → `Hora real del evento: 20:00` ✅

### Phase 1 — Critical Path to Autonomy (completada 2026-04-20)

- AUTH-02: Token cache persiste en `.token_cache.json` (90 días)
- AUTH-03: `auth.py --verify` retorna exit 0/1 para cron no-interactivo
- POST-04: VTT 106K chars descargados, transcripts E2E validados en GF
- OP-02: binid con `op_query_mode=flat` genera PREVIA sin errores

**Brownfield (Phase 0):**
- AUTH-01, MODE-01, PRE-01, PRE-02, POST-01, POST-02, POST-03, OP-01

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
| pytest via /Users/lucas/Library/Python/3.11/bin/pytest (conflicto paquete uno) | ✓ Locked |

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

**Milestone v1.0 completo.** El bot está listo para producción.

Próximos pasos sugeridos (fuera del scope de v1):
- Configurar cron en servidor (weekly.sh ya existe)
- Monitorear primeras ejecuciones reales
- Agregar alertas si el bot falla para un cliente

---
*Initialized: 2026-04-18*
*Last updated: 2026-04-20 (Phase 3 complete — Milestone v1.0 alcanzado)*
