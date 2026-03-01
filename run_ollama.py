"""
Run Cozmo with Ollama as the LLM backend.

Usage:
    1. Make sure Ollama is running:  ollama serve
    2. Run:  python run_ollama.py
"""

import os
import ollama
from dotenv import load_dotenv
from COZMO_control import main

load_dotenv()

# Initialize an explicit client to avoid localhost resolution issues
_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
_model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
client = ollama.Client(host=_host)


def ollama_chat(messages):
    """Send messages to Ollama and return the raw reply."""
    response = client.chat(
        model=_model,
        messages=messages,
    )
    return {
        "text": response["message"]["content"],
        "input_tokens": response.get("prompt_eval_count", 0),
        "output_tokens": response.get("eval_count", 0)
    }


if __name__ == "__main__":
    main(ollama_chat)
