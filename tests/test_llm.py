"""
Tests unitarios para llm._split_chunks() — función pura, sin llamadas LLM.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from llm import _split_chunks, CHUNK_SIZE, CHUNK_OVERLAP, CHUNK_THRESHOLD


def test_split_chunks_short():
    """Texto corto (< CHUNK_THRESHOLD) → 1 solo chunk."""
    text = "A" * 1000
    chunks = _split_chunks(text)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_split_chunks_exact_chunk_size():
    """Texto exactamente CHUNK_SIZE chars → 2 chunks (el overlap genera un segundo chunk pequeño)."""
    text = "B" * CHUNK_SIZE
    chunks = _split_chunks(text)
    # chunk[0] = texto[0:CHUNK_SIZE], start = CHUNK_SIZE - CHUNK_OVERLAP < CHUNK_SIZE → loop de nuevo
    assert len(chunks) == 2
    assert len(chunks[0]) == CHUNK_SIZE
    assert len(chunks[1]) == CHUNK_OVERLAP


def test_split_chunks_long():
    """Texto largo (130K chars) → múltiples chunks."""
    text = "C" * 130_000
    chunks = _split_chunks(text)
    # Con CHUNK_SIZE=60K y CHUNK_OVERLAP=5K: chunk2 empieza en 55K, chunk3 en 110K
    assert len(chunks) == 3


def test_split_chunks_overlap():
    """El inicio del chunk N+1 solapa con el final del chunk N."""
    text = "X" * 130_000
    chunks = _split_chunks(text)
    assert len(chunks) >= 2
    # El chunk[1] debe empezar justo donde termina chunk[0] menos el overlap
    end_chunk0 = CHUNK_SIZE
    start_chunk1_expected = end_chunk0 - CHUNK_OVERLAP
    # Verificar que la longitud de chunk[0] es CHUNK_SIZE
    assert len(chunks[0]) == CHUNK_SIZE
    # chunk[1] empieza en CHUNK_SIZE - CHUNK_OVERLAP del texto original
    assert chunks[1] == text[start_chunk1_expected: start_chunk1_expected + CHUNK_SIZE]


def test_split_chunks_empty():
    """Texto vacío → lista vacía."""
    chunks = _split_chunks("")
    assert chunks == []


def test_split_chunks_preserva_contenido():
    """La reconstrucción sin overlap reproduce el texto original."""
    text = "D" * 130_000
    chunks = _split_chunks(text)
    # Reconstruir: chunk[0] completo + de cada chunk siguiente, solo la parte nueva (sin overlap)
    reconstructed = chunks[0]
    for chunk in chunks[1:]:
        reconstructed += chunk[CHUNK_OVERLAP:]
    assert reconstructed == text
