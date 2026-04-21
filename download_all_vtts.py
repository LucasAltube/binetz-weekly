#!/usr/bin/env python3
"""
Download all VTT transcripts for the weekly meetings.
Uses auth.py for token (device code flow if needed).
"""

import sys
import re
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))
from auth import get_token

import requests

USER_ID = "c8dc2bf9-fe3d-4265-bf94-e6ae6f9f448c"

# All meetings with their transcript IDs (week of 06-09/04/2026)
MEETINGS = {
    "COT_0406": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19aV0psTWpGbU5ESXRObVE1TUMwME1tVmxMV0V3TkRZdE9UTmlNVFkxTnpFellqRmhAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWldKbE1qRm1OREl0Tm1RNU1DMDBNbVZsTFdFd05EWXRPVE5pTVRZMU56RXpZakZoQHRocmVhZC52MqEw2Tw3MGFlY2FjOS0xODM2LTQ0NmMtYWI3Yi1hZmQwNDM0ODY2YzQtMTc3NTQ4ODkwOS1UcmFuc2NyaXB0VjI="
    },
    "COT_0413": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19aV0psTWpGbU5ESXRObVE1TUMwME1tVmxMV0V3TkRZdE9UTmlNVFkxTnpFellqRmhAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWldKbE1qRm1OREl0Tm1RNU1DMDBNbVZsTFdFd05EWXRPVE5pTVRZMU56RXpZakZoQHRocmVhZC52MqEw2TwzODY2ZDUyNi03ZTQ4LTQ0MDktYWViYy02NzEzNzcyZTU3MTAtMTc3NjA5MjUxMC1UcmFuc2NyaXB0VjI="
    },
    "JAN_0406": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19aR1ZqTnpVeFpqZ3RZMkkxTnkwME1UUmlMVGxrWmpFdFpqZzJPVFV3TlRZME5HWXlAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWkdWak56VXhaamd0WTJJMU55MDBNVFJpTFRsa1pqRXRaamcyT1RVd05UWTBOR1l5QHRocmVhZC52MqEw2TwzYWE0Njg3ZC05YzVjLTQzYzgtYjE1ZS00YjVlYTJiY2NjMmEtMTc3NTQ5ODQ5MS1UcmFuc2NyaXB0VjI="
    },
    "JDT_0407": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19aalZrTVRjNVl6RXRPV1l3WWkwMFpHWTBMV0ZtWVdNdFl6VTNaRFE1T0ROak9EWXlAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWmpWa01UYzVZekV0T1dZd1lpMDBaR1kwTFdGbVlXTXRZelUzWkRRNU9ETmpPRFl5QHRocmVhZC52MqEw2TwzODlkMTZhOC1lYzE4LTQ5MjMtYjg0Ny05ZGRlOWMzMjY3MDItMTc3NTU4MTMwMi1UcmFuc2NyaXB0VjI="
    },
    "CAB_0407": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19ZakkyWmpGbE1ESXRZMk00T1MwME5tSmlMVGd5WkRVdE1USTVZemM1TlRFMFl6VmxAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWWpJMlpqRmxNREl0WTJNNE9TMDBObUppTFRneVpEVXRNVEk1WXpjNU5URTBZelZsQHRocmVhZC52MqEw2TxmZmMzNGRkZi1mMzVlLTQ1YWItYmVlZC0zYjUzNzAwZDdkZmYtMTc3NTU4MzMwNC1UcmFuc2NyaXB0VjI="
    },
    "FRA_0408": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19OMll5TUdRNU9HWXRObUZqWWkwME5ESXdMVGc0TTJNdFlUQTNZekU0TWpVM09UVmtAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfTjJZeU1HUTVPR1l0Tm1GallpMDBOREl3TFRnNE0yTXRZVEEzWXpFNE1qVTNPVFZrQHRocmVhZC52MqEw2TxkYWVlZmFhYy00OTk0LTRmMjctOTMyOS0zNWQ3ZGQ1M2Y1OGYtMTc3NTY2MDUwNS1UcmFuc2NyaXB0VjI="
    },
    "VOY_0408": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19aakUwT1dKbFpqVXRNR1JqWWkwMFlqbGlMVGxrTVdFdE1USTNaRFUxTURnMFpUUmhAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWmpFME9XSmxaalV0TUdSallpMDBZamxpTFRsa01XRXRNVEkzWkRVMU1EZzBaVFJoQHRocmVhZC52MqEw2TwzNGQwNDNiZS0wYTJmLTQzYjgtOTU0Ni05YmQwYzg5M2NiZjctMTc3NTY2OTYxMS1UcmFuc2NyaXB0VjI="
    },
    "RIP_0408": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19NMk15WWpnMFpXUXRPV1JsTmkwMFlqTTNMV0l5TnpNdE5EWmlOVEprTWpBMFptRmxAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfTTJNeVlqZzBaV1F0T1dSbE5pMDBZak0zTFdJeU56TXRORFppTlRKa01qQTBabUZsQHRocmVhZC52MqEw2Tw0MTllMTE3Mi1hYmRlLTQwNTUtYmI4OC05NTljOTZhYWMxODMtMTc3NTY1MTU5NC1UcmFuc2NyaXB0VjI="
    },
    "GF_0409": {
        "meeting_id": "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19aVEExTURJMk56WXRNRE0xWlMwMFptWXpMV0ZsWTJNdFpUVTJaV05oT0RnNE5UTmxAdGhyZWFkLnYy",
        "transcript_id": "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfWlRBMU1ESTJOell0TURNMVpTMDBabVl6TFdGbFkyTXRaVFUyWldOaE9EZzROVE5sQHRocmVhZC52MqEw2TxkZDAxYWQ5YS1mOGFlLTQzYmMtODNiZC0xMTkzNTZhYmI3NWMtMTc3NTc1NDI3MS1UcmFuc2NyaXB0VjI="
    },
    # BINID uses Diego's organizer - may need different approach
    "BINID_0408": {
        "meeting_id": "MSowMmI0NGU5Yi0xMWZkLTQzNDQtOGE2MS1lMGZkNzljODE5MGQqMCoqMTk6bWVldGluZ19ObU00WldGaE5EUXRNekF5WXkwME1UUmtMV0k1Tm1RdE1EaG1ZekUyTkRBMk56UTJAdGhyZWFkLnYy",
        "transcript_id": None  # Could not resolve - organizer is Diego
    },
}

def parse_vtt_to_text(vtt: str) -> str:
    lines = []
    for line in vtt.split("\n"):
        line = line.strip()
        if not line or line.startswith("WEBVTT") or line.startswith("NOTE"):
            continue
        if re.match(r"^\d{2}:\d{2}:\d{2}\.\d{3}\s*-->", line):
            continue
        line = re.sub(r"<v([^>]+)>", r"\1: ", line)
        line = re.sub(r"<[^>]+>", "", line)
        if line:
            lines.append(line)
    return "\n".join(lines)


def main():
    print("Getting access token...", flush=True)
    token = get_token()
    print(f"Token OK ({len(token)} chars)", file=sys.stderr)
    
    output_dir = Path(__file__).parent / "vtt_downloads"
    output_dir.mkdir(exist_ok=True)
    
    results = {}
    for name, info in MEETINGS.items():
        if info["transcript_id"] is None:
            print(f"\nSKIP {name}: no transcript_id", file=sys.stderr)
            results[name] = "SKIPPED"
            continue
        
        print(f"\nDownloading {name}...", file=sys.stderr)
        url = f"https://graph.microsoft.com/v1.0/users/{USER_ID}/onlineMeetings/{info['meeting_id']}/transcripts/{info['transcript_id']}/content"
        
        try:
            resp = requests.get(url, headers={
                "Authorization": f"Bearer {token}"
            }, timeout=60)
            
            if resp.status_code == 200:
                vtt = resp.text
                text = parse_vtt_to_text(vtt)
                
                # Save raw VTT
                (output_dir / f"raw_{name}.vtt").write_text(vtt, encoding="utf-8")
                # Save parsed text
                (output_dir / f"text_{name}.txt").write_text(text, encoding="utf-8")
                
                print(f"  OK: {len(vtt)} chars VTT, {len(text)} chars text", file=sys.stderr)
                results[name] = f"OK ({len(text)} chars)"
            else:
                print(f"  ERROR {resp.status_code}: {resp.text[:200]}", file=sys.stderr)
                results[name] = f"ERROR {resp.status_code}"
        except Exception as e:
            print(f"  EXCEPTION: {e}", file=sys.stderr)
            results[name] = f"EXCEPTION: {e}"
    
    print("\n\n=== RESULTS ===", file=sys.stderr)
    for name, status in results.items():
        print(f"  {name}: {status}", file=sys.stderr)


if __name__ == "__main__":
    main()
