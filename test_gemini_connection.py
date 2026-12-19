"""
Independent Gemini API Connection Test Script
Tests SDK installation, API key configuration, model accessibility,
and text generation via the official google-genai SDK.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Ensure we load from the project root .env
PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


def run_gemini_test(custom_key=None, custom_model=None):
    print("=" * 60)
    print("       GEMINI API INDEPENDENT CONNECTION TEST")
    print("=" * 60)

    # 1. Verify SDK installation
    print("\n[1/5] Checking Google Gen AI SDK...")
    try:
        from google import genai
        from google.genai import types
        sdk_version = getattr(genai, "__version__", "installed")
        print(f"  ✓ google-genai SDK is available (version: {sdk_version})")
    except ImportError as e:
        print(f"  ✗ Failed to import google.genai: {e}")
        print("    Fix: Run 'pip install google-genai'")
        return False

    # 2. Verify API Key Configuration
    print("\n[2/5] Checking GEMINI_API_KEY...")
    api_key = custom_key or os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("  ✗ GEMINI_API_KEY is not configured or is empty in .env")
        print(f"    Location checked: {PROJECT_ROOT / '.env'}")
        print("    Please set your key: GEMINI_API_KEY=AIzaSy... in .env")
        return False
    else:
        # Mask the key for security (never display full key)
        masked = api_key[:6] + "..." + api_key[-4:] if len(api_key) > 10 else "***"
        print(f"  ✓ GEMINI_API_KEY found: {masked}")

    # 3. Verify Model Configuration
    print("\n[3/5] Checking Model Identifier...")
    model_name = custom_model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    print(f"  ✓ Target model: {model_name}")

    # 4. Attempt Client Initialization & Request
    print("\n[4/5] Initializing genai.Client & Sending Test Request...")
    try:
        with genai.Client(api_key=api_key) as client:
            print("  ✓ Client initialized successfully")
            print("  ... Sending prompt: 'Hello! Respond with: Gemini is connected successfully.'")
            response = client.models.generate_content(
                model=model_name,
                contents="Hello! Respond with: Gemini is connected successfully.",
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=100
                )
            )

            # 5. Verify Response Text
            print("\n[5/5] Validating Response...")
            if not response:
                print("  ✗ Empty response object received from Gemini API")
                return False

            raw_text = getattr(response, "text", None)
            if not raw_text or not raw_text.strip():
                print("  ✗ Response has no text property or is empty")
                return False

            print(f"  ✓ Response received successfully ({len(raw_text)} chars):")
            print("-" * 50)
            print(f"  {raw_text.strip()}")
            print("-" * 50)
            print("\n>> RESULT: GEMINI CONNECTION TEST PASSED! <<\n")
            return True

    except Exception as e:
        err_msg = str(e)
        print(f"  ✗ Gemini request failed: {type(e).__name__}: {err_msg}")

        # Diagnosis hints
        if "API_KEY_INVALID" in err_msg or "400" in err_msg or "403" in err_msg:
            print("    HINT: The API key appears invalid or unauthorized.")
        elif "RESOURCE_EXHAUSTED" in err_msg or "429" in err_msg:
            print("    HINT: Quota limit reached for this API key or model.")
        elif "NOT_FOUND" in err_msg or "404" in err_msg:
            print(f"    HINT: Model '{model_name}' was not found. Try 'gemini-2.5-flash' or 'gemini-2.0-flash'.")
        elif "connection" in err_msg.lower() or "timeout" in err_msg.lower():
            print("    HINT: Network connectivity or DNS issue connecting to Google APIs.")

        return False


if __name__ == "__main__":
    key_arg = sys.argv[1] if len(sys.argv) > 1 else None
    model_arg = sys.argv[2] if len(sys.argv) > 2 else None
    success = run_gemini_test(key_arg, model_arg)
    sys.exit(0 if success else 1)
