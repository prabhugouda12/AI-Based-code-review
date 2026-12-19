import os
import sys
from pathlib import Path
from dotenv import load_dotenv

sys.stdout.reconfigure(line_buffering=True)
load_dotenv(Path.cwd() / ".env", override=True)
api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")

from google import genai

client = genai.Client(api_key=api_key)

print("Listing models...", flush=True)
try:
    pager = client.models.list()
    count = 0
    for m in pager:
        print(f"Model: {m.name}", flush=True)
        count += 1
        if count >= 15:
            break
except Exception as e:
    err = str(e)
    if api_key in err:
        err = err.replace(api_key, "[REDACTED]")
    print(f"Error listing models: {err}", flush=True)
