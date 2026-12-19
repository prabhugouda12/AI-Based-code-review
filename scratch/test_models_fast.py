import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

sys.stdout.reconfigure(line_buffering=True)
load_dotenv(Path.cwd() / ".env", override=True)
api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")

from google import genai
from google.genai import types

client = genai.Client(api_key=api_key)

models = [
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-2.5-pro"
]

for m in models:
    try:
        t0 = time.time()
        resp = client.models.generate_content(
            model=m,
            contents="Say 'OK'",
            config=types.GenerateContentConfig(max_output_tokens=10)
        )
        print(f"SUCCESS with {m} in {time.time()-t0:.2f}s: {resp.text.strip()}")
        break
    except Exception as e:
        err = str(e)
        if api_key in err: err = err.replace(api_key, "[REDACTED]")
        print(f"FAILED {m}: {err[:120]}")
