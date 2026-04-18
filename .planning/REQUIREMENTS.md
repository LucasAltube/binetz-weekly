# Requirements: Clientes Weekly Bot

**Defined:** 2026-04-18
**Core Value:** El bot debe funcionar de forma 100% autónoma sin intervención manual — detectar modo, bajar transcript, analizar con LLM, y publicar en Teams para todos los clientes todos los días hábiles.

## v1 Requirements

### Auth & Deployment

- [x] **AUTH-01**: Auth delegada funciona con Device Code Flow y cache 90 días (ya implementado)
- [ ] **AUTH-02**: Cache de token persiste en servidor de cron sin necesidad de re-autenticación interactiva
- [ ] **AUTH-03**: Bot corre en cron (18h ARG, lun-vie) sin supervisión humana

### Mode Detection

- [x] **MODE-01**: Bot detecta automáticamente PREVIA vs POST según día del cliente (ya implementado)
- [ ] **MODE-02**: `fecha_reunion` se obtiene del evento de calendario real (no hardcoded a 17:00)

### PREVIA

- [x] **PRE-01**: Genera HTML de PREVIA con accionables pendientes y contexto OP (ya implementado)
- [x] **PRE-02**: PATCH si ya existe PREVIA de la semana, POST si no (idempotente) (ya implementado)
- [ ] **PRE-03**: `find_last_post` es robusto — no depende de displayName hardcodeado del usuario

### POST / Transcripts

- [x] **POST-01**: Genera HTML de POST con 4 secciones (accionables anteriores, temas, cambios OP, sugerencias) (ya implementado)
- [x] **POST-02**: VTT se descarga con requests directo (no graph_call) para evitar truncamiento (ya implementado)
- [x] **POST-03**: Chunking map-reduce paralelo (4 threads) para VTT > 80K chars (ya implementado)
- [ ] **POST-04**: Transcripts se bajan y procesan end-to-end (Application Access Policy validada en producción)
- [ ] **POST-05**: Modo degradado limpio cuando no hay transcript — genera POST parcial con aviso
- [ ] **POST-06**: POST es idempotente — no duplica si ya existe post de la misma semana

### OpenProject Integration

- [x] **OP-01**: Queries SQL directo (psycopg2): tickets por status, horas semana, tickets sin mov +30d (ya implementado)
- [ ] **OP-02**: Queries OP funcionan correctamente para clientes con `op_query_mode=flat` (binid)

### Quality & Observability

- [ ] **TEST-01**: Tests unitarios para `render_previa()` y `render_post()` en templates.py
- [ ] **TEST-02**: Tests unitarios para parsing VTT y chunking LLM
- [ ] **TEST-03**: Tests unitarios para lógica de detección de modo (PREVIA vs POST)
- [ ] **OBS-01**: Logs estructurados por cliente con resultado (ok / degraded / error) en cada ejecución

### Skill MCP

- [ ] **SKILL-01**: Skill MCP `clientes-weekly` sincronizado con el código actual (modos, clientes, constraints)

## v2 Requirements

### Mejoras futuras

- **NOTIF-01**: Alertas automáticas si el bot falla para un cliente (Slack/Teams a canal interno)
- **ADMIN-01**: Script de re-run manual por cliente sin modificar config
- **MULTI-01**: Soporte para clientes con múltiples reuniones semanales
- **CAL-01**: Lectura del horario real del evento de calendario para `fecha_reunion` con fallback a config

## Out of Scope

| Feature | Reason |
|---------|--------|
| API REST de OpenProject | Granularidad insuficiente para horas/semana vs SQL directo |
| CSS en mensajes Teams | Teams solo renderiza subset HTML — CSS ignorado silenciosamente |
| UI de administración | Config vía config.py es suficiente para el tamaño del equipo |
| Multi-tenant / multi-empresa | Scope es solo clientes Binetz |
| Webhooks entrantes | El bot es outbound solamente |
| graph_call MCP para VTT | Trunca a ~2000 chars — siempre requests directo |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUTH-02 | Phase 1 | Pending |
| AUTH-03 | Phase 1 | Pending |
| MODE-02 | Phase 2 | Pending |
| PRE-03 | Phase 2 | Pending |
| POST-04 | Phase 1 | Pending |
| POST-05 | Phase 2 | Pending |
| POST-06 | Phase 2 | Pending |
| OP-02 | Phase 1 | Pending |
| TEST-01 | Phase 3 | Pending |
| TEST-02 | Phase 3 | Pending |
| TEST-03 | Phase 3 | Pending |
| OBS-01 | Phase 3 | Pending |
| SKILL-01 | Phase 3 | Pending |

**Coverage:**
- v1 requirements: 18 total (7 ya validados / brownfield, 11 pendientes)
- Mapped to phases: 13 (pendientes)
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-18*
*Last updated: 2026-04-18 after GSD new-project init (brownfield)*
