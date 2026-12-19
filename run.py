import os
from pathlib import Path
from dotenv import load_dotenv

# Ensure .env from project root is explicitly loaded before creating the app
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
