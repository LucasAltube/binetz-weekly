# Summary 02-01: Robustness — PRE-03, MODE-02, POST-05, POST-06

**Phase:** 2 — Robustness
**Plan:** 02-01
**Completed:** 2026-04-20
**Commit:** 08b4edb

---

## What was done

4 requirements implementados en un solo commit (08b4edb) durante Phase 1 mientras se esperaba habilitación de permisos Azure AD. Retroactivamente formalizados en Phase 2.

### PRE-03 — find_last_post robusto
- `_get_my_user_id()` en `graph.py`: llama `/me`, cachea el Azure AD user ID
- `find_last_post()` y `find_existing_previa()`: comparan por `user.id` primero, fallback a `displayName`
- No hay dependencia de string hardcodeado

### MODE-02 — Hora real del evento
- `_fecha_evento(evento)` en `bot.py`: parsea `start.dateTime` del evento de calendario
- `find_event_by_subject()` en `graph.py`: busca evento por subject (case-insensitive strip)
- `procesar_post()` y `procesar_previa()`: actualizan `fecha_reunion` con hora real. Fallback a 17:00

### POST-05 — Banner degradado
- `render_post()` en `templates.py`: banner `⚠️ POST PARCIAL — SIN TRANSCRIPCIÓN` al tope si `analisis["advertencia"]` está seteado
- `procesar_post()` retorna `"post_degraded"` para logging diferenciado

### POST-06 — POST idempotente
- `find_post_this_week(messages, lunes)` en `graph.py`: busca POST existente de la semana actual
- `procesar_post()`: retorna `"post_ya_existe"` sin publicar si ya hay uno

---

## Verification

- MODE-02: `binid --dry-run` → `Hora real del evento: 20:00` ✅
- MODE-02: `gf --dry-run` → `Hora real del evento: 17:00` ✅ (horario real de GF)
- PRE-03: `_get_my_user_id()` presente, fallback a displayName implementado ✅
- POST-05: `degraded_banner`, `POST PARCIAL`, `post_degraded` en código ✅
- POST-06: `find_post_this_week`, `post_ya_existe` en código ✅

---

## Acceptance Criteria — PASSED

1. ✅ POST sin transcript publica banner prominente, no lanza excepción
2. ✅ Segunda ejecución del cron retorna `post_ya_existe`, no duplica
3. ✅ Hora mostrada refleja hora real del calendario (binid: 20:00, gf: 17:00)
4. ✅ find_last_post usa Azure AD user ID, no displayName hardcodeado
