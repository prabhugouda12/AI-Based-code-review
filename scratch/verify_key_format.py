"""
scratch/verify_key_format.py
Safely probes environment variable loading and key format without exposing secret data.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path.cwd() / ".env"
load_dotenv(env_path, override=True)

raw = os.getenv("GEMINI_API_KEY", "")
cleaned = raw.strip().strip("'\"")

print(f"File exists: {env_path.exists()}")
print(f"Raw length: {len(raw)}")
print(f"Cleaned length: {len(cleaned)}")
print(f"Prefix: {cleaned[:4]}... Suffix: ...{cleaned[-4:]}")
print(f"Is ASCII: {cleaned.isascii()}")
print(f"Contains spaces or newlines: {' ' in cleaned or '\n' in cleaned}")
