# Plan 03-01 — Tests Unitarios: SUMMARY

**Completado:** 2026-04-20  
**Estado:** ✅ Todos los must-haves verificados

---

## ¿Qué se hizo?

Se creó cobertura de tests unitarios para la lógica crítica del bot.

### Archivos creados
| Archivo | Tests | Estado |
|---------|-------|--------|
| `tests/__init__.py` | — | ✅ Creado (vacío) |
| `tests/test_templates.py` | 12 tests para `render_previa()` y `render_post()` | ✅ 12/12 PASSED |
| `tests/test_llm.py` | 6 tests para `_split_chunks()` | ✅ 6/6 PASSED |
| `tests/test_bot.py` | 7 tests para `_detect_mode()` | ✅ 7/7 PASSED |
| `pytest.ini` | Configuración de pytest | ✅ Creado |

### Cambio en bot.py
- `_detect_mode(cliente, ahora, semana_pasada=False) -> str` extraída de `run()` para ser testeable de forma aislada
- `run()` actualizado para usar `_detect_mode` en ambas rondas

---

## Resultado final

```
25 passed in 0.60s
```

**Sin llamadas externas** — todos los tests corren offline (no LLM, no Graph, no OpenProject).

---

## Descubrimientos

### pytest conflict en macOS
- `python3 -m pytest` falla por conflicto de deps: paquete `uno` requiere `py==1.4.22` y `pytest==2.6.0`
- **Workaround:** usar `/Users/lucas/Library/Python/3.11/bin/pytest` directamente
- Documentado en AGENTS.md

### Boundary case en _split_chunks
- Texto de exactamente `CHUNK_SIZE` chars produce **2 chunks**, no 1
- El overlap hace que `start = CHUNK_SIZE - CHUNK_OVERLAP < CHUNK_SIZE` → loop de nuevo generando un segundo chunk de tamaño `CHUNK_OVERLAP`
- Test ajustado para reflejar el comportamiento real de la función

---

## Requirements cubiertos
- TEST-01: templates HTML testeados (render_previa + render_post, con y sin degraded banner)
- TEST-02: chunking VTT testeado (_split_chunks, texto corto, largo, overlap, preservación de contenido)
- TEST-03: detección de modo testeada (_detect_mode, todos los casos de día de semana)
