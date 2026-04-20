# Plan 03-02 — Logging + Skill MCP: SUMMARY

**Completado:** 2026-04-20  
**Estado:** ✅ Todos los must-haves verificados

---

## ¿Qué se hizo?

### Task 1 — Logging estructurado JSON en bot.py (OBS-01)

Se modificó `run()` para emitir una línea JSON por cliente al final de cada procesamiento:

```json
{"ts": "2026-04-20T12:35:39", "cliente": "gf", "modo": "previa", "resultado": "ok"}
```

**Campos:**
- `ts`: timestamp local ARG (ISO 8601)
- `cliente`: alias del cliente
- `modo`: "post" o "previa"
- `resultado`: normalizado a `ok | degraded | error | post_ya_existe`

**Normalización de resultados raw:**
| Raw | Normalizado |
|-----|-------------|
| `post_ok`, `previa_creada`, `previa_editada`, `dry_run` | `ok` |
| `post_degraded` | `degraded` |
| `post_ya_existe` | `post_ya_existe` |
| `error_fatal: ...`, `error_definitivo: ...` | `error` |

Cubre tanto el loop principal como el retry loop. Verificado con `--dry-run --cliente gf`.

### Task 2 — Skill MCP `clientes-weekly` actualizado (SKILL-01) ✓ aprobado por Lucas

Se identificaron y documentaron 4 gaps vs el checklist del plan:

| Gap | Sección agregada |
|-----|-----------------|
| Constraint Teams HTML | Nueva regla `⛔ REGLA DE FORMATO — Teams HTML permitido` |
| find_last_post por Azure AD user ID | Paso 2 del flujo PREVIA (y POST) — nota con `from.user.id` |
| Banner degradado `post_degraded` | `Paso 0b — Modo degradado` en flujo POST |
| Idempotencia POST `post_ya_existe` | `Paso 0 — Verificar idempotencia` en flujo POST |

---

## Requirements cubiertos
- OBS-01: logging estructurado JSON por cliente (`ts`, `cliente`, `modo`, `resultado`)
- SKILL-01: skill MCP `clientes-weekly` sincronizado con Phase 1+2 (4 gaps documentados)
