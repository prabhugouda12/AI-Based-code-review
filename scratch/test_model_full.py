import os
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.stdout.reconfigure(line_buffering=True)
load_dotenv(Path.cwd() / ".env", override=True)
api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")

from google import genai
from google.genai import types

client = genai.Client(api_key=api_key)

test_models = ["gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemini-3.5-flash-lite"]

for m in test_models:
    print(f"\nTesting {m}...")
    try:
        resp = client.models.generate_content(
            model=m,
            contents="Explain binary search in one sentence."
        )
        print(f"Model {m} response:\n{resp.text.strip()}")
    except Exception as e:
        err = str(e)
        if api_key in err: err = err.replace(api_key, "[REDACTED]")
        print(f"Failed {m}: {err[:150]}")
