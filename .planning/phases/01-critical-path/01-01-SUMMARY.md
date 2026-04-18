---
phase: 01-critical-path
plan: "01"
subsystem: cron-auth
tags: [cron, auth, weekly.sh, deployment, token-cache]
dependency_graph:
  requires: []
  provides: [weekly.sh-funcional, auth-verify-mode, env-template]
  affects: [bot.py-invocation, server-deployment]
tech_stack:
  added: []
  patterns: [token-cache-via-env, non-interactive-verify-exit-codes]
key_files:
  created: [.env.example]
  modified: [weekly.sh, auth.py]
decisions:
  - "TOKEN_CACHE_FILE configurable via TOKEN_CACHE_PATH env var para soporte de cron en directorio distinto"
  - "--verify usa exit codes (0=válido, 1=inválido) para integración no-interactiva en shell scripts"
metrics:
  duration: "~10 min"
  completed: "2026-04-18"
  tasks: 2
  files: 3
requirements:
  - AUTH-02
  - AUTH-03
---

# Phase 01 Plan 01: Cron + Auth Production Fix Summary

**One-liner:** weekly.sh reescrito para invocar python bot.py directamente con venv, verificación de token no-interactiva vía auth.py --verify con exit codes, y .env.example completo como fuente de verdad de variables del servidor.

## What Was Built

### Task 1: Reescribir weekly.sh para producción (commit: 25025eb)

- Reemplazó la llamada a `opencode --no-stream "..."` por `python bot.py "$@"` directo
- Agrega activación de venv (`.venv` o `venv`), `set -euo pipefail`
- Verifica el token con `python auth.py --verify` antes de ejecutar — falla rápido si el token expiró
- Log con timestamps en cada paso, exit code del bot propagado correctamente
- Header con cron entry documentado (21h UTC = 18h ARG)

- `.env.example` reescrito desde cero como template completo con:
  - `CLIENT_ID`, `TENANT_ID`, `CLIENT_SECRET`, `FORCE_DELEGATED`, `USER_UPN`, `USER_ID`
  - `TOKEN_CACHE_PATH` (comentado, con instrucción de uso)
  - `OP_DB_HOST`, `OP_DB_PORT`, `OP_DB_NAME`, `OP_DB_USER`, `OP_DB_PASSWORD`
  - `OPENAI_API_BASE`, `OPENAI_API_KEY`
  - Comentarios descriptivos en cada variable

### Task 2: Agregar --verify y TOKEN_CACHE_PATH a auth.py (commit: e83f206)

- `TOKEN_CACHE_FILE` ahora configurable via `TOKEN_CACHE_PATH` env var:
  ```python
  _default_cache = Path(__file__).parent / ".token_cache.json"
  TOKEN_CACHE_FILE = Path(os.getenv("TOKEN_CACHE_PATH", str(_default_cache)))
  ```
- Modo `--verify` no-interactivo en `__main__`:
  - Chequea cache MSAL → `app.get_accounts()` → `acquire_token_silent()`
  - Exit 0 si token válido
  - Exit 1 (stderr) si sin cuentas o token expirado
  - Modo interactivo original preservado cuando no se pasa `--verify`

## Verification Results

| Check | Result |
|-------|--------|
| `bash -n weekly.sh` (syntax) | ✅ PASS |
| `grep "python bot.py" weekly.sh` | ✅ PASS |
| `! grep "opencode" weekly.sh` | ✅ PASS |
| `python3 -c "import auth"` | ✅ PASS |
| `python3 auth.py --verify` sin cache → exit 1 | ✅ PASS |
| `TOKEN_CACHE_PATH=/tmp/test.json` → `auth.TOKEN_CACHE_FILE` | ✅ PASS |
| `.env.example` tiene todas las variables requeridas | ✅ PASS |

## Commits

| Task | Commit | Message |
|------|--------|---------|
| 1 | 25025eb | feat(01-01): reescribir weekly.sh para produccion autonoma |
| 2 | e83f206 | feat(01-01): agregar --verify y TOKEN_CACHE_PATH a auth.py |

## Deviations from Plan

None — plan ejecutado exactamente como fue escrito.

## Known Stubs

None.

## Self-Check: PASSED

- `weekly.sh` exists ✅
- `.env.example` exists ✅
- `auth.py` modified with TOKEN_CACHE_PATH and --verify ✅
- Commits 25025eb and e83f206 present ✅
