import sys
import os
import time
from pathlib import Path
from dotenv import load_dotenv

sys.stdout.reconfigure(line_buffering=True)
load_dotenv(Path.cwd() / ".env", override=True)
api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")

from google import genai
from google.genai import types

client = genai.Client(api_key=api_key)

models = ["gemini-3.8-flash", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-2.5-flash"]
for m in models:
    t0 = time.time()
    try:
        resp = client.models.generate_content(
            model=m,
            contents="Say 'Gemini is connected successfully!' and nothing else.",
            config=types.GenerateContentConfig(
                max_output_tokens=30
            )
        )
        reply = getattr(resp, "text", "")
        print(f"SUCCESS with model {m} ({time.time() - t0:.2f}s): {reply.strip()}", flush=True)
        break
    except Exception as e:
        err_str = str(e)
        if api_key in err_str:
            err_str = err_str.replace(api_key, "[REDACTED]")
        print(f"FAILED with model {m} ({time.time() - t0:.2f}s): {err_str}", flush=True)
