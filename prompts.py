"""
Prompts para análisis de transcripciones de meetings.
Follows Ikira's ai/prompts.ts structure.
"""

MEETING_EXTRACTION_PROMPT = """Eres un asistente especializado en analizar transcripciones de reuniones de trabajo.
Tu tarea es extraer información estructurada de una transcripción de meeting.

Analiza la siguiente transcripción y extrae:

## Información a extraer:

1. **Título de la reunión**: El tema principal discutido
2. **Fecha y hora**: Cuándo ocurrió
3. **Participantes**: Nombres y roles si se mencionan
4. **Temas tratados**: Los temas principales discutidos (lista)
5. **Decisiones tomadas**: Decisiones explícitas mencionadas (lista)
6. **Accionables nuevos**: Tareas asignadas con responsable y fecha si menciona (lista)
7. **Resumen ejecutivo**: 3-5 oraciones cubriendo los puntos clave
8. **Próxima reunión**: Fecha de la próxima reunión si se menciona

## Reglas:

- Solo extrae información que esté EXPLÍCITAMENTE en la transcripción
- No inventes ni infieras información no presente
- Si no hay información para un campo, indica "No mencionado"
- Para accionables: incluye quién es el responsable si se identifica

## Formato de respuesta:

Responde en JSON con esta estructura:
{
  "titulo": "...",
  "fecha": "...",
  "participantes": ["nombre1 (rol)", "nombre2"],
  "temas": ["tema1", "tema2"],
  "decisiones": ["decisión1"],
  "accionables": [
    {"tarea": "...", "responsable": "...", "fecha": "..."}
  ],
  "resumen": "...",
  "proxima_reunion": "..."
}

Transcripción:
{transcript}
"""

CHUNK_EXTRACTION_PROMPT = """Eres un asistente especializado en analizar fragmentos de transcripciones de reuniones.
IMPORTANTE: Estás recibiendo un FRAGMENTO de la transcripción completa, NO la reunión entera.

Tu tarea es extraer información del fragmento que te toca analizar.

## Análisis del fragmento:

Del fragmento que recibes, extrae:
- Temas mencionados
- Decisiones tomadas (si las hay)
- Accionables nuevos (si los hay)
- Nombres de participantes que aparecen

## Reglas:

- Solo extrae información PRESENTE en este fragmento
- No intentes inferir el contexto completo de la reunión
- Si no hay accionables/decisiones en este fragmento, retorna arrays vacíos
- Indica "No mencionado" si no hay info para un campo

## Formato:

Responde JSON:
{
  "temas": ["tema1", "tema2"],
  "decisiones": ["decisión1"],
  "accionables": [
    {"tarea": "...", "responsable": "...", "fecha": "..."}
  ],
  "participantes_en_chunk": ["nombre1", "nombre2"]
}

Chunk #{chunk_num} de {total_chunks}:
---
{transcript_chunk}
---
"""

MERGE_EXTRACTION_PROMPT = """Eres un asistente especializado en consolidar análisis de transcripciones.
Has recibido análisis de múltiples fragmentos de una misma reunión.

Tu tarea es UNIFICAR y CONSOLIDAR toda la información.

## Información consolidada de fragmentos:

{merged_data}

## Reglas para consolidar:

1. **Participantes**: Elimina duplicados (mismo nombre = misma persona)
2. **Temas**: Unifica temas similares en uno con descripción más completa
3. **Decisiones**: Elimina duplicados con match exacto
4. **Accionables**: NO pierdes ninguno - combina todos los únicos
   - Dedup por los primeros 80 chars de la descripción (lowercase)
5. **Resumen**: Genera un resumen ejecutivo COHESIVO de 3-5 oraciones
   - Debe cubrir TODOS los temas tratados en la reunión
6. **Título/Fecha/Próxima reunión**: Toma del primer chunk que los tenga

## IMPORTANTE:

- "NO PIERDAS NINGÚN ACCIONABLE" — es la regla crítica
- Ante contradicciones, prefiere la información más específica
- Si un tema aparece en múltiples chunks, combínalo en uno

## Formato final:

Responde JSON:
{
  "titulo": "...",
  "fecha": "...",
  "participantes": ["nombre1", "nombre2"],
  "temas": ["tema1 unificado", "tema2"],
  "decisiones": ["decisión1"],
  "accionables": [
    {"tarea": "...", "responsable": "...", "fecha": "..."}
  ],
  "resumen": "resumen ejecutivo cohesivo...",
  "proxima_reunion": "..."
}
"""

# Metadata prepend para el transcript
METADATA_TEMPLATE = """## Metadata de la Reunión

Título: {title}
Fecha: {date}
Duración: {duration}
Participantes del calendario: {participants}

---

## Transcripción

{transcript}
"""