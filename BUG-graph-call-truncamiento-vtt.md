# MCP - Bug: graph_call trunca transcripts VTT

**Autor:** Lucas Altube | **Fecha:** 2026-04-09

## Contexto

El skill `clientes-weekly` descarga transcripciones de reuniones de Teams via la Graph API endpoint:
```
GET /me/onlineMeetings/{id}/transcripts/{transcriptId}/content?$format=text/vtt
```

La descarga se realiza a traves de la tool MCP `graph_call`, que actua como proxy a Microsoft Graph.

## Problema

La tool `graph_call` trunca el contenido de respuestas no-JSON (como `text/vtt`) a ~2000 caracteres en el campo `body_preview`.

Para una reunion de 1 hora, el archivo VTT completo pesa ~100-200KB. Sin embargo, `graph_call` solo devuelve los primeros ~2000 chars, lo que equivale a ~2 minutos de transcripcion.

### Evidencia

| Reunion | Duracion real | Contenido recibido | Truncado? |
|---------|--------------|-------------------|-----------|
| GF (09/04/2026) | 68 min (17:04-18:12) | hasta 00:02:11 | SI |
| CAB (07/04/2026) | 75 min (17:35-18:49) | hasta 00:01:33 | SI |
| GF (26/03/2026) | 65 min (17:03-18:09) | ~2 min | SI |
| CAB (31/03/2026) | 31 min (17:34-18:05) | ~2 min | SI |

El bug afecta a TODAS las reuniones, sin excepcion. No depende del cliente ni de la duracion.

### Respuesta de graph_call

```json
{
  "data": {
    "status_code": 200,
    "content_type": "text/vtt",
    "body_preview": "WEBVTT\r\n\r\n00:00:35.259 --> 00:00:36.019\r\n<v Luciano Capellan>Es el Lu.</v>\r\n..."
  }
}
```

El campo `body_preview` tiene un limite hardcodeado. El contenido completo de la Graph API se pierde en el proxy.

## Root Cause

En `server.py` (o la implementacion de `graph_call` en `tools/`), las respuestas HTTP se serializan a JSON. Cuando el `content-type` no es `application/json`, el body se almacena en un campo `body_preview` que trunca el contenido.

La Graph API SI devuelve el VTT completo como stream HTTP. El truncamiento ocurre exclusivamente en el proxy MCP.

## Impacto

- El skill `clientes-weekly` no puede generar resumenes completos de reuniones
- Las secciones 2 y 3 del POST semanal (temas tratados + accionables) quedan incompletas
- El equipo recibe posts con advertencias de "transcripcion parcial"
- Afecta a los ~10 clientes con weekly semanal

## Solucion propuesta

### Opcion A: Devolver body completo (recomendada)

Cuando `content-type` no es `application/json`, devolver el body completo en lugar de truncarlo:

```python
if 'application/json' not in content_type:
    return {
        "status_code": response.status_code,
        "content_type": content_type,
        "body": response.text  # completo, sin truncar
    }
```

Riesgo: archivos muy grandes podrian exceder limites de la respuesta MCP. Mitigar con un limite razonable (~500KB).

### Opcion B: Guardar en archivo temporal

Para respuestas grandes, guardar el contenido en un archivo temporal y devolver la ruta:

```python
import tempfile
with tempfile.NamedTemporaryFile(mode='w', suffix='.vtt', delete=False) as f:
    f.write(response.text)
    return {"file_path": f.name, "content_type": content_type, "size_bytes": len(response.text)}
```

El agente luego leeria el archivo con la tool Read.

### Opcion C: Paginacion por offset/limit

Agregar parametros opcionales `offset` y `limit` a `graph_call` para respuestas de texto largo:

```python
graph_call("GET", endpoint, params='{"$format": "text/vtt"}', offset=0, limit=50000)
```

## Workaround actual

Documentado en el skill `clientes-weekly`. El agente:
1. Indica explicitamente que el transcript esta truncado
2. No inventa contenido que no este en el fragmento recibido
3. Las secciones que no dependen del transcript (accionables anteriores, datos de OP) se generan completas

## Verificacion

Despues del fix, verificar con:
1. Descargar transcript de GF o CAB via `graph_call`
2. Verificar que el VTT contenga timestamps hasta el final de la reunion (ej: 01:00:00 para 1h)
3. Verificar que el campo ya no sea `body_preview` sino `body` o equivalente completo

## Notas adicionales

- El scope `OnlineMeetingTranscript.Read.All` esta habilitado y funciona correctamente
- La Graph API v1.0 soporta el endpoint de transcripts sin problemas
- El bug NO esta en Microsoft, esta en nuestro proxy MCP
- Prioridad alta: afecta la utilidad principal del skill de weeklys
- La wiki_write tambien fallo (git dubious ownership en /app/wiki) -- reportar como segundo bug
