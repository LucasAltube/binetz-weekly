---
plan: 01-02
phase: 01-critical-path
status: complete
completed_at: 2026-04-20
---

# Summary: Plan 01-02 — Diagnóstico E2E + Validación Phase 1

## Qué se construyó

- `bot.py`: flag `--diagnose` que testea la pipeline completa (calendario → meeting → transcripts → VTT → OP → chat) sin publicar nada en Teams.

## Checkpoint — Resultados

**Paso 1 — GF diagnose (POST-04):**
```
Calendario: 3 eventos, reunión encontrada
Meeting resuelto. Transcripts: 3, para esta fecha: True
VTT descargado: 106016 chars
OP (tree): 34 tickets, 0 personas con horas, 21 sin movimiento
Chat: 5 mensajes recientes leídos OK
✅ GF: diagnose_ok
```

**Paso 2 — binid dry-run (OP-02):**
```
Modo PREVIA — reunión del 22/04
Hora real del evento: 20:00
[DRY RUN] PREVIA generada (768 chars)
✅ BINID: dry_run
```

**Paso 3 — auth --verify:**
```
Token válido. Modo: delegated. Cache: .token_cache.json
Exit: 0
```

**Paso 4 — weekly.sh:**
```
Sintaxis OK
python bot.py "$@"  (línea 31)
```

## Bloqueos resueltos durante la validación

1. **Admin consent faltante**: los permisos delegados `Calendars.Read`, `Chat.ReadWrite`, `OnlineMeetings.Read` no estaban en la app registration. Diego los agregó.
2. **Allow public client flows deshabilitado**: Azure AD rechazaba Device Code Flow en apps con `CLIENT_SECRET`. Diego habilitó el toggle en Authentication.

## Requirements validados

- ✅ POST-04: Transcripts se bajan y procesan end-to-end (VTT 106K chars descargado)
- ✅ OP-02: binid con `op_query_mode=flat` genera PREVIA sin errores de SQL
- ✅ AUTH-02: token cache persiste en `.token_cache.json` (90 días)
- ✅ AUTH-03: `auth.py --verify` retorna exit 0 con cache válido
