"""
Run Cozmo with Google Gemini as the LLM backend.

Usage:
    python run_gemini.py

Uses the Gemini REST API directly (no SDK required).
"""

import os
import requests
import json
from dotenv import load_dotenv
from COZMO_control import main

# ─── Gemini API Key (loaded from .env) ───────────────────────────────────

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

if not GEMINI_API_KEY or GEMINI_API_KEY == "your-gemini-api-key-here":
    print("ERROR: GEMINI_API_KEY not set. Copy .env.example to .env and add your key.")
    print("       Get a key at https://aistudio.google.com/apikey")
    exit(1)

GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"


# ─── LLM function ────────────────────────────────────────────────────────

def gemini_chat(messages):
    """Send messages to Gemini via REST API and return the raw reply."""
    # Extract system prompt and user message from messages list
    system_prompt = ""
    gemini_contents = []
    for msg in messages:
        if msg["role"] == "system":
            system_prompt = msg["content"]
        else:
            role = "user" if msg["role"] == "user" else "model"
            gemini_contents.append({"role": role, "parts": [{"text": msg["content"]}]})

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": gemini_contents,
    }

    try:
        resp = requests.post(GEMINI_URL, headers={"Content-Type": "application/json"},
                              json=payload, timeout=30)
        if resp.status_code != 200:
            return {"text": f"[mood:idle] [speech:Brain error {resp.status_code}]"}
        
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})

        return {
            "text": text,
            "input_tokens": usage.get("promptTokenCount", 0),
            "output_tokens": usage.get("candidatesTokenCount", 0)
        }
    except Exception as e:
        print(f"   ⚠ Gemini error: {e}")
        return {"text": "[mood:idle] [speech:Sorry brain error]"}


if __name__ == "__main__":
    main(gemini_chat)
