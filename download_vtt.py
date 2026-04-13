#!/usr/bin/env python3
"""
Download full VTT transcript from Microsoft Teams meeting.
Bypasses MCP truncation by using requests directly with access token.
"""

import os
import sys
import re
import json
import requests
import pathlib
from pathlib import Path

# Token por variable de entorno o argumento
def get_token():
    """Get token from ENV or prompt."""
    token = os.environ.get("MS365_ACCESS_TOKEN")
    if token:
        return token.strip()
    
    # Read from .env file if exists
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        for line in env_file.read_text().split("\n"):
            if line.startswith("MS365_ACCESS_TOKEN="):
                return line.split("=", 1)[1].strip()
    
    return None

def parse_vtt_to_text(vtt: str) -> str:
    """Parse VTT to plain text, removing timestamps and speaker tags."""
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

def get_token_device_flow():
    """Get token using device code flow."""
    from urllib.parse import urlencode
    
    # Request device code
    auth_url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/devicecode"
    data = {
        "client_id": CLIENT_ID,
        "scope": " ".join(SCOPES)
    }
    
    resp = requests.post(auth_url, data=data, timeout=30)
    if resp.status_code != 200:
        print(f"ERROR getting device code: {resp.status_code} {resp.text}", file=sys.stderr)
        sys.exit(1)
    
    device_data = resp.json()
    print(f"\n📱 Go to: {device_data['verification_uri']}", file=sys.stderr)
    print(f"   Code: {device_data['user_code']}", file=sys.stderr)
    print("   Waiting for authentication...\n", file=sys.stderr)
    
    # Poll for token
    token_url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    while True:
        import time
        time.sleep(5)
        
        token_data = {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "client_id": CLIENT_ID,
            "device_code": device_data["device_code"]
        }
        
        token_resp = requests.post(token_url, data=token_data, timeout=30)
        if token_resp.status_code == 200:
            return token_resp.json()["access_token"]
        elif token_resp.status_code == 400:
            error = token_resp.json().get("error", "")
            if error == "authorization_pending":
                continue
            elif error == "expired_token":
                print("ERROR: Device code expired. Run again.", file=sys.stderr)
                sys.exit(1)
        print(f"ERROR: {token_resp.status_code} {token_resp.text}", file=sys.stderr)
        sys.exit(1)

def get_transcript(user_id: str, meeting_id: str, transcript_id: str, token: str) -> str:
    """Download transcript content."""
    url = f"https://graph.microsoft.com/v1.0/users/{user_id}/onlineMeetings/{meeting_id}/transcripts/{transcript_id}/content"
    
    resp = requests.get(url, headers={
        "Authorization": f"Bearer {token}"
    }, timeout=30)
    
    print(f"Status: {resp.status_code}", file=sys.stderr)
    print(f"Headers: {resp.headers.get('Content-Type')}", file=sys.stderr)
    
    if resp.status_code != 200:
        print(f"ERROR downloading: {resp.status_code} {resp.text}", file=sys.stderr)
        sys.exit(1)
    
    return resp.text

def save_local(content: str, path: Path):
    """Save content to file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"💾 Saved: {path}", file=sys.stderr)

def main(meeting_id: str = None, transcript_id: str = None, user_id: str = None):
    """
    Download VTT transcript.
    
    Usage: python download_vtt.py [meeting_id] [transcript_id] [user_id]
    
    If no args provided, uses IB weekly 6/4 defaults.
    
    Token: desde variable env MS365_ACCESS_TOKEN o archivo .env
    """
    
    # Defaults: IB weekly 6/4/2026
    if not meeting_id:
        meeting_id = "MSplYTIwM2UzYy1jZTdiLTRiYTMtYTRhNy1kYzQ5Y2RjOTZlYjQqMCoqMTk6bWVldGluZ19OalZrT1RJd05EVXRZakJqTVMwME5EVTVMV0V4TkRndFpqRmtZamsxTURGaFkySXdAdGhyZWFkLnYy"
    if not transcript_id:
        transcript_id = "ktVizInGAAAAi_B6lATZRTE5Om1lZXRpbmdfTmpWa09USXdORFV0WWpCak1TMDBORFU1TFdFeE5EZ3RaakZrWWprMU1ERmhZMkl3QHRocmVhZC52MqEw2Tw4MmFkMTc5OC05NjViLTQ2MDgtYWM3Zi0yYTk2MmFhYjM1NWItMTc3NTQ5NTc3Ny1UcmFuc2NyaXB0VjI="
    if not user_id:
        user_id = "c8dc2bf9-fe3d-4265-bf94-e6ae6f9f448c"
    
    print("🔐 Getting access token...", file=sys.stderr)
    token = get_token()
    if not token:
        print("ERROR: No token. Set MS365_ACCESS_TOKEN env var or create .env file", file=sys.stderr)
        print("To get token: F12 in Teams → Application → Local Storage → buscar credentialType=AccessToken → copiar 'secret'", file=sys.stderr)
        sys.exit(1)
    
    print("📥 Downloading VTT...", file=sys.stderr)
    vtt = get_transcript(user_id, meeting_id, transcript_id, token)
    
    # Save VTT raw
    output_dir = Path(__file__).parent / "vtt_downloads"
    save_local(vtt, output_dir / f"raw_{meeting_id[:20]}.vtt")
    
    # Parse and save plain text
    text = parse_vtt_to_text(vtt)
    save_local(text, output_dir / f"text_{meeting_id[:20]}.txt")
    
    print(f"\n✅ Complete!", file=sys.stderr)
    print(f"   VTT: {len(vtt)} chars", file=sys.stderr)
    print(f"   Text: {len(text)} chars", file=sys.stderr)

if __name__ == "__main__":
    args = sys.argv[1:]
    main(
        meeting_id=args[0] if len(args) > 0 else None,
        transcript_id=args[1] if len(args) > 1 else None,
        user_id=args[2] if len(args) > 2 else None
    )