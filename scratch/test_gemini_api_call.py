"""
scratch/test_gemini_api_call.py
Test real Google Gemini API call with google-genai SDK.
NEVER exposes or prints API key.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

env_path = Path.cwd() / ".env"
load_dotenv(env_path, override=True)

api_key = os.getenv("GEMINI_API_KEY", "").strip().strip("'\"")

if not api_key:
    print("ERROR: GEMINI_API_KEY is missing or empty.")
    sys.exit(1)

print(f"Loaded GEMINI_API_KEY (Length: {len(api_key)})")

try:
    from google import genai
    from google.genai import types
    print("google-genai SDK successfully imported.")
except ImportError as e:
    print(f"ERROR importing google-genai: {e}")
    sys.exit(1)

models_to_test = [
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
]

# Deduplicate
models_to_test = list(dict.fromkeys(models_to_test))

client = genai.Client(api_key=api_key)

print(f"\nTesting models: {models_to_test}")

success = False
for model_name in models_to_test:
    print(f"\n--- Testing Model: {model_name} ---")
    try:
        response = client.models.generate_content(
            model=model_name,
            contents="Say 'Gemini API connection is active and working!' and nothing else.",
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=100
            )
        )
        reply_text = getattr(response, "text", "")
        print(f"  Result: SUCCESS")
        print(f"  Model Response: {reply_text.strip()}")
        success = True
        break
    except Exception as exc:
        err_msg = str(exc)
        # Sanitize error message just in case the key appears in URL or query params
        if api_key in err_msg:
            err_msg = err_msg.replace(api_key, "[REDACTED_API_KEY]")
        print(f"  Result: FAILED - {err_msg}")

if success:
    print("\n✅ Real Gemini API request succeeded!")
else:
    print("\n❌ All tested models failed.")
    sys.exit(1)
