#!/usr/bin/env python3
"""
Analyze meeting transcript using Ikira's chunking map-reduce approach.
Handles transcripts >80K chars with parallel chunk processing.
"""

import os
import sys
import json
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any, Optional

# Config
CHUNK_THRESHOLD = 80000   # ~20K tokens → single-pass
CHUNK_SIZE = 60000      # ~15K tokens per chunk
CHUNK_OVERLAP = 5000    # ~1.25K tokens overlap
BATCH_SIZE = 3  # Parallel LLM calls

# Import prompts
from prompts import (
    MEETING_EXTRACTION_PROMPT,
    CHUNK_EXTRACTION_PROMPT,
    MERGE_EXTRACTION_PROMPT,
    METADATA_TEMPLATE
)

# LiteLLM config
LITELLM_BASE = "https://litellm.binetz.com"
LITELLM_API_KEY = os.environ.get("LITELLM_API_KEY", "sk-Wvi1mo7YZUGH_6QiDjVZPQ")


def read_transcript(file_path: str) -> str:
    """Read transcript from file."""
    path = Path(file_path)
    if not path.exists():
        print(f"ERROR: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)
    return path.read_text(encoding="utf-8")


def split_into_chunks(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """
    Split text into chunks with sliding window overlap.
    
    Ikira's approach: sliding window with overlap
    [0..60K] → chunk 1
    [55K..115K] → chunk 2 (starts 5K before previous end)
    """
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap
    
    return chunks


def call_llm(prompt: str, schema: Dict = None) -> Dict:
    """Call LiteLLM with structured output."""
    import requests
    
    messages = [{"role": "user", "content": prompt}]
    
    # If schema provided, use function calling
    tools = None
    if schema:
        tools = [{
            "type": "function",
            "function": {
                "name": "extract_meeting_info",
                "description": "Extract structured meeting information",
                "parameters": schema
            }
        }]
    
    payload = {
        "model": "sonnet",
        "messages": messages,
        "temperature": 0.1,
        "max_tokens": 4000
    }
    
    if tools:
        payload["tools"] = tools
    
    headers = {
        "Authorization": f"Bearer {LITELLM_API_KEY}",
        "Content-Type": "application/json"
    }
    
    resp = requests.post(
        f"{LITELLM_BASE}/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=60
    )
    
    if resp.status_code != 200:
        print(f"LLM ERROR: {resp.status_code} {resp.text}", file=sys.stderr)
        return {}
    
    result = resp.json()
    
    if tools and "choices" in result:
        tool_call = result["choices"][0].get("message", {}).get("tool_calls", [])
        if tool_call:
            return json.loads(tool_call[0]["function"]["arguments"])
    
    # Fallback: parse from text
    try:
        content = result["choices"][0]["message"]["content"]
        # Try to extract JSON
        json_match = re.search(r'\{.*\}', content, re.DOTALL)
        if json_match:
            return json.loads(json_match.group())
    except:
        pass
    
    return {}


def analyze_short(text: str, metadata: str = "") -> Dict:
    """Single-pass analysis for short transcripts."""
    full_prompt = MEETING_EXTRACTION_PROMPT.replace("{{transcript}}", metadata + text)
    return call_llm(full_prompt)


def analyze_chunk(text: str, chunk_num: int, total: int) -> Dict:
    """Analyze a single chunk."""
    prompt = CHUNK_EXTRACTION_PROMPT.format(
        chunk_num=chunk_num,
        total_chunks=total,
        transcript_chunk=text
    )
    return call_llm(prompt)


def merge_extractions(results: List[Dict]) -> Dict:
    """Merge chunk results with deduplication."""
    merged = {
        "temas": [],
        "decisiones": [],
        "accionables": [],
        "participantes": [],
        "resumenes": []
    }
    
    seen_temas = set()
    seen_decisiones = set()
    seen_accionables = set()
    seen_participantes = set()
    
    for r in results:
        # Temas
        for tema in r.get("temas", []):
            tema_lower = tema.lower().strip()
            if tema_lower and tema_lower not in seen_temas:
                merged["temas"].append(tema)
                seen_temas.add(tema_lower)
        
        # Decisiones
        for dec in r.get("decisiones", []):
            dec_lower = dec.lower().strip()
            if dec_lower and dec_lower not in seen_decisiones:
                merged["decisiones"].append(dec)
                seen_decisiones.add(dec_lower)
        
        # Accionables (dedup by first 80 chars)
        for acc in r.get("accionables", []):
            acc_key = str(acc.get("tarea", ""))[:80].lower().strip()
            if acc_key and acc_key not in seen_accionables:
                merged["accionables"].append(acc)
                seen_accionables.add(acc_key)
        
        # Participantes
        for part in r.get("participantes_en_chunk", []):
            part_lower = part.lower().strip()
            if part_lower and part_lower not in seen_participantes:
                merged["participantes"].append(part)
                seen_participantes.add(part_lower)
        
        # Resumenes para consolidar
        if r.get("resumen"):
            merged["resumenes"].append(r["resumen"])
    
    return merged


def analyze_long(chunks: List[str], metadata: str = "") -> Dict:
    """Map-reduce for long transcripts."""
    print(f"📄 Processing {len(chunks)} chunks in parallel...", file=sys.stderr)
    
    # Phase 2: Map - parallel chunk analysis
    chunk_results = []
    with ThreadPoolExecutor(max_workers=BATCH_SIZE) as executor:
        futures = {
            executor.submit(analyze_chunk, chunk, i+1, len(chunks)): i 
            for i, chunk in enumerate(chunks)
        }
        
        for future in as_completed(futures):
            idx = futures[future]
            try:
                result = future.result()
                chunk_results.append((idx, result))
                print(f"   Chunk {idx+1}/{len(chunks)} done", file=sys.stderr)
            except Exception as e:
                print(f"   Chunk {idx+1} failed: {e}", file=sys.stderr)
    
    # Sort by index
    chunk_results.sort(key=lambda x: x[0])
    results = [r for _, r in chunk_results]
    
    # Phase 3a: Merge determinístico
    merged = merge_extractions(results)
    
    # Phase 3b: Reduce - consolidación final
    merged_json = json.dumps(merged, ensure_ascii=False)
    reduce_prompt = MERGE_EXTRACTION_PROMPT.replace("{merged_data}", merged_json)
    
    final = call_llm(reduce_prompt)
    
    return final


def main(transcript_file: str, title: str = "", date: str = "", duration: str = "", participants: str = ""):
    """
    Analyze meeting transcript.
    
    Usage: python analyze_transcript.py <transcript_file> [title] [date] [duration] [participants]
    """
    
    print(f"📖 Reading: {transcript_file}", file=sys.stderr)
    text = read_transcript(transcript_file)
    
    print(f"📊 Text length: {len(text)} chars", file=sys.stderr)
    
    # Build metadata
    metadata = ""
    if title or date or duration or participants:
        metadata = METADATA_TEMPLATE.format(
            title=title or "No especificado",
            date=date or "No especificado",
            duration=duration or "No especificado",
            participants=participants or "No mencionados",
            text=""  # placeholder, will be appended later
        )
        # Remove the placeholder line
        metadata = metadata.replace("\n\n{text}\n\"\"\"", "").replace("{text}", "")
    
    # Decision: short-circuit or map-reduce
    if len(text) <= CHUNK_THRESHOLD:
        print(f"🚀 Short-circuit mode (≤{CHUNK_THRESHOLD} chars)", file=sys.stderr)
        result = analyze_short(text, metadata)
    else:
        print(f"🚀 Map-reduce mode ({len(text)} chars)", file=sys.stderr)
        chunks = split_into_chunks(text)
        print(f"📑 Split into {len(chunks)} chunks", file=sys.stderr)
        result = analyze_long(chunks, metadata)
    
    # Output JSON
    print("\n" + "="*50, file=sys.stderr)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    # Save to file
    output_path = Path(transcript_file).with_suffix(".analysis.json")
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n💾 Saved: {output_path}", file=sys.stderr)


if __name__ == "__main__":
    args = sys.argv[1:]
    main(
        transcript_file=args[0] if len(args) > 0 else "transcript.txt",
        title=args[1] if len(args) > 1 else "",
        date=args[2] if len(args) > 2 else "",
        duration=args[3] if len(args) > 3 else "",
        participants=args[4] if len(args) > 4 else ""
    )