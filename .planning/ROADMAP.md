# Roadmap: Clientes Weekly Bot

**Project:** Clientes Weekly Bot
**Core value:** Bot 100% autónomo sin intervención manual para todos los clientes
**Milestone:** v1 — Production-ready autonomous bot

---

## Phases

- [x] **Phase 1: Critical Path to Autonomy** — Bot corre sin supervisión: transcripts end-to-end, token cache en servidor, cron funcional, OP para todos los clientes
- [x] **Phase 2: Robustness** — Casos borde manejados limpiamente: modo degradado sin transcript, POST idempotente, fecha dinámica del calendario, find_last_post sin hardcoding
- [x] **Phase 3: Quality & Observability** — Tests, logs estructurados, y skill MCP sincronizado con el código

---

## Phase Details

### Phase 1: Critical Path to Autonomy
**Goal**: El bot corre en producción de forma autónoma: descarga y procesa transcripts reales, persiste el token entre ejecuciones de cron, y maneja todos los clientes incluido binid
**Depends on**: Phase 0 (brownfield — ya completo)
**Requirements**: AUTH-02, AUTH-03, POST-04, OP-02
**Success Criteria** (what must be TRUE):
  1. El cron ejecuta a las 18h ARG sin prompt interactivo de auth — el token se reutiliza del cache en disco
  2. Un transcript VTT de una reunión real se descarga completo y el POST se genera con contenido del transcript (no vacío)
  3. El cliente `binid` (op_query_mode=flat) genera PREVIA y POST sin errores de query OP
  4. El bot completa el loop para los 10 clientes configurados en un día hábil sin intervención manual
**Plans:** 2 plans
Plans:
- [x] 01-01-PLAN.md — Fix cron (weekly.sh → python bot.py) + auth --verify + .env.example completo
- [x] 01-02-PLAN.md — Agregar --diagnose a bot.py + checkpoint validación E2E (POST-04 + OP-02)

**UI hint**: no

### Phase 2: Robustness
**Goal**: El bot maneja sin crashes todos los casos borde: reunión sin transcript, POST ya publicado, hora de reunión variable, y búsqueda de post anterior sin dependencia de nombre de usuario
**Depends on**: Phase 1
**Requirements**: MODE-02, PRE-03, POST-05, POST-06
**Success Criteria** (what must be TRUE):
  1. Cuando no hay transcript disponible, el bot publica un POST parcial con aviso visible — no lanza excepción ni queda en blanco
  2. Si el cron corre dos veces el mismo día para un cliente, no aparece un segundo POST duplicado en el canal de Teams
  3. La hora mostrada en PREVIA/POST refleja la hora real del evento de calendario del cliente, no 17:00 hardcodeado
  4. `find_last_post` encuentra el post anterior correctamente aunque el displayName del usuario haya cambiado o difiera entre entornos
**Plans:** 1 plan
Plans:
- [x] 02-01-PLAN.md — PRE-03 (user ID robusto) + MODE-02 (hora real evento) + POST-05 (banner degradado) + POST-06 (POST idempotente)

**UI hint**: no

### Phase 3: Quality & Observability
**Goal**: El bot tiene cobertura de tests sobre lógica crítica, emite logs estructurados que permiten auditar resultados por cliente, y el skill MCP refleja el estado real del código
**Depends on**: Phase 2
**Requirements**: TEST-01, TEST-02, TEST-03, OBS-01, SKILL-01
**Success Criteria** (what must be TRUE):
  1. `pytest` pasa sin errores cubriendo `render_previa()`, `render_post()`, parsing VTT, chunking, y detección de modo PREVIA/POST
  2. Cada ejecución del bot emite una línea de log por cliente con campos: cliente, modo, resultado (`ok` / `degraded` / `error`), y timestamp
  3. El skill MCP `clientes-weekly` refleja los clientes activos, modos, constraints de VTT/Teams y decisiones clave del código actual
**Plans:** 2 plans
Plans:
- [x] 03-01-PLAN.md — Tests unitarios (templates, chunking VTT, detección de modo)
- [x] 03-02-PLAN.md — Logging estructurado por cliente + actualización skill MCP
**UI hint**: no

---

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Critical Path to Autonomy | 2/2 | Complete | 2026-04-20 |
| 2. Robustness | 1/1 | Complete | 2026-04-20 |
| 3. Quality & Observability | 2/2 | Complete | 2026-04-20 |

---

## Coverage

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUTH-02 | Phase 1 | ✅ Complete |
| AUTH-03 | Phase 1 | ✅ Complete |
| POST-04 | Phase 1 | ✅ Complete |
| OP-02 | Phase 1 | ✅ Complete |
| MODE-02 | Phase 2 | ✅ Complete |
| PRE-03 | Phase 2 | ✅ Complete |
| POST-05 | Phase 2 | ✅ Complete |
| POST-06 | Phase 2 | ✅ Complete |
| TEST-01 | Phase 3 | ✅ Complete |
| TEST-02 | Phase 3 | ✅ Complete |
| TEST-03 | Phase 3 | ✅ Complete |
| OBS-01 | Phase 3 | ✅ Complete |
| SKILL-01 | Phase 3 | ✅ Complete |

**Mapped:** 13/13 v1 pending requirements ✓
**Orphans:** 0 ✓

---
*Generated: 2026-04-18*
*Brownfield baseline: AUTH-01, MODE-01, PRE-01, PRE-02, POST-01, POST-02, POST-03, OP-01 (already implemented)*
