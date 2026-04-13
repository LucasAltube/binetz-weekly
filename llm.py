"""
Análisis de transcripts VTT con LLM (LiteLLM proxy de Binetz).

Incluye chunking para transcripciones largas (>80K chars):
- Chunks de 60K con 5K de overlap
- Análisis en paralelo por chunk
- Merge pass para consolidar resultados
"""

import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
logger = logging.getLogger(__name__)

_client = None

CHUNK_SIZE = 60_000
CHUNK_OVERLAP = 5_000
CHUNK_THRESHOLD = 80_000


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            base_url=os.getenv("LLM_BASE_URL", "https://llm.binetz.com/v1"),
            api_key=os.getenv("LLM_API_KEY"),
        )
    return _client


def _get_model() -> str:
    return os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")


def _parse_json_response(raw: str) -> dict | list | None:
    """Extrae JSON de una respuesta que puede venir con markdown fences."""
    raw = raw.strip()
    if raw.startswith("```"):
        parts = raw.split("```")
        if len(parts) >= 2:
            raw = parts[1]
            if raw.startswith("json"):
                raw = raw[4:]
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.error(f"JSON inválido: {raw[:500]}")
        return None


def _llm_call(system: str, user: str, max_tokens: int = 4000) -> str:
    """Llamada básica al LLM, devuelve texto crudo."""
    client = _get_client()
    response = client.chat.completions.create(
        model=_get_model(),
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.1,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()


# ── Chunking ────────────────────────────────────────────────

def _split_chunks(text: str) -> list[str]:
    """Divide texto en chunks con overlap."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunks.append(text[start:end])
        start = end - CHUNK_OVERLAP
    return chunks


CHUNK_EXTRACTION_PROMPT = """Sos un asistente que analiza un FRAGMENTO de transcripción de reunión de consultoría IT.
Este es el chunk {chunk_num} de {total_chunks} de la transcripción completa.

Extraé de ESTE FRAGMENTO:
1. TEMAS: temas discutidos en este fragmento (bullets concisos)
2. ACCIONABLES: compromisos concretos mencionados. Para cada uno: tarea, responsable, fecha.
3. DECISIONES: decisiones tomadas en este fragmento.

Devolvé SOLO JSON:
{{"temas": [...], "accionables": [{{"tarea": "...", "responsable": "...", "fecha": ""}}], "decisiones": [...]}}

REGLAS: No inventes. Si no hay accionables explícitos, lista vacía. Español rioplatense."""


MERGE_PROMPT = """Recibiste extracciones parciales de {total_chunks} fragmentos de una misma reunión.
Consolidá en un análisis FINAL unificado:

1. TEMAS: unificá y deduplicá temas (máx 7 bullets)
2. ACCIONABLES: unificá, eliminá duplicados, mantené el más completo si hay repetidos
3. DECISIONES: unificá y deduplicá (máx 5)

Extracciones parciales:
{partial_results}

Devolvé SOLO JSON final:
{{"temas": [...], "accionables": [{{"tarea": "...", "responsable": "...", "fecha": ""}}], "decisiones": [...]}}

No inventes. Solo consolidá lo que ya fue extraído."""


def _analyze_chunk(chunk: str, chunk_num: int, total: int) -> dict:
    """Analiza un chunk individual."""
    system = CHUNK_EXTRACTION_PROMPT.format(chunk_num=chunk_num, total_chunks=total)
    raw = _llm_call(system, f"Fragmento de transcripción:\n\n{chunk}")
    result = _parse_json_response(raw)
    if result is None:
        return {"temas": [], "accionables": [], "decisiones": []}
    return result


def _merge_extractions(partials: list[dict], total_chunks: int) -> dict:
    """Merge pass: consolida extracciones parciales en resultado final."""
    user = MERGE_PROMPT.format(
        total_chunks=total_chunks,
        partial_results=json.dumps(partials, ensure_ascii=False, indent=2),
    )
    raw = _llm_call(
        "Consolidás análisis parciales de reuniones en un resultado final coherente. Solo JSON.",
        user,
        max_tokens=4000,
    )
    result = _parse_json_response(raw)
    if result is None:
        # Fallback: concatenar todo
        temas = []
        accionables = []
        decisiones = []
        for p in partials:
            temas.extend(p.get("temas", []))
            accionables.extend(p.get("accionables", []))
            decisiones.extend(p.get("decisiones", []))
        return {"temas": temas[:7], "accionables": accionables, "decisiones": decisiones[:5]}
    return result


# ── API pública ─────────────────────────────────────────────

SYSTEM_PROMPT = """Sos un asistente que analiza transcripciones de reuniones de consultoría IT.
A partir de la transcripción VTT, extraé:

1. TEMAS TRATADOS: lista de los temas principales discutidos (máx 7 bullets concisos)
2. ACCIONABLES NUEVOS: compromisos concretos mencionados en la reunión. Para cada uno incluí:
   - Descripción de la tarea
   - Responsable (si se mencionó, sino "sin asignar")
   - Fecha límite (si se mencionó, sino vacío)
3. DECISIONES: decisiones tomadas durante la reunión (máx 5)

Devolvé SOLO JSON válido con esta estructura:
{
  "temas": ["tema 1", "tema 2", ...],
  "accionables": [{"tarea": "...", "responsable": "...", "fecha": ""}],
  "decisiones": ["decisión 1", ...]
}

REGLAS DURAS:
- No inventes información que no esté en la transcripción.
- Si el transcript es muy corto (< 3 minutos), indicalo en un campo "advertencia".
- Si no se mencionan accionables explícitamente, devolvé lista vacía. No inferir.
- Usá español rioplatense."""


def analizar_transcript(vtt_text: str) -> dict:
    """
    Analiza un VTT y extrae temas, accionables y decisiones.
    Si el texto supera 80K chars, usa chunking automático.
    Devuelve dict con {temas, accionables, decisiones, advertencia?, chunked?}.
    """
    if len(vtt_text) > CHUNK_THRESHOLD:
        logger.info(f"Transcript largo ({len(vtt_text)} chars), activando chunking...")
        chunks = _split_chunks(vtt_text)
        logger.info(f"Dividido en {len(chunks)} chunks de ~{CHUNK_SIZE} chars")

        # Análisis en paralelo
        partials = [None] * len(chunks)
        with ThreadPoolExecutor(max_workers=min(4, len(chunks))) as executor:
            futures = {
                executor.submit(_analyze_chunk, chunk, i + 1, len(chunks)): i
                for i, chunk in enumerate(chunks)
            }
            for future in as_completed(futures):
                idx = futures[future]
                try:
                    partials[idx] = future.result()
                except Exception as e:
                    logger.error(f"Error en chunk {idx + 1}: {e}")
                    partials[idx] = {"temas": [], "accionables": [], "decisiones": []}

        # Merge pass
        result = _merge_extractions(partials, len(chunks))
        result["chunked"] = True
        result["chunks_count"] = len(chunks)
        return result

    # Transcript corto: análisis directo
    raw = _llm_call(SYSTEM_PROMPT, f"Transcripción VTT de la reunión:\n\n{vtt_text}")
    result = _parse_json_response(raw)
    if result is None:
        return {
            "temas": [],
            "accionables": [],
            "decisiones": [],
            "advertencia": "Error al parsear respuesta del LLM",
        }
    return result


def actualizar_accionables_anteriores(accionables_previos: list[dict], vtt_text: str) -> list[dict]:
    """
    Dado los accionables del POST anterior y el transcript actual,
    determina cuáles fueron resueltos y cuáles siguen pendientes.
    """
    if not accionables_previos:
        return []

    # Para esta función usamos solo los primeros 50K del VTT (suficiente para
    # detectar menciones de accionables, no necesitamos análisis completo)
    prompt = f"""Tengo estos accionables de la reunión anterior:
{json.dumps(accionables_previos, ensure_ascii=False, indent=2)}

Y esta es la transcripción de la reunión de hoy:
{vtt_text[:50000]}

Para cada accionable, determiná si:
- ✅ Se resolvió (mencionado como hecho/cerrado en la reunión)
- ⏳ Sigue pendiente (no se mencionó o se dijo que sigue en curso)
- 🔴 Vencido (tenía fecha y ya pasó sin resolverse)

Devolvé JSON array con el formato:
[{{"tarea": "...", "responsable": "...", "estado": "✅|⏳|🔴", "nota": "breve contexto"}}]

No inventar. Si no se mencionó el accionable en la reunión, marcarlo como ⏳."""

    raw = _llm_call(
        "Actualizás el estado de accionables basándote en transcripciones. Solo JSON.",
        prompt,
        max_tokens=3000,
    )
    result = _parse_json_response(raw)
    if result is None or not isinstance(result, list):
        return [
            {"tarea": a.get("tarea", "?"), "estado": "⏳", "nota": "no se pudo verificar"}
            for a in accionables_previos
        ]
    return result
