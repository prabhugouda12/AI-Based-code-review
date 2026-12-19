# AI CodeReview Pro

> Intelligent Code Analysis Platform — **Phase 1: Authentication & Core Architecture**

AI CodeReview Pro is a modular, secure, and production-grade developer platform designed to deliver automated code reviews, vulnerability detection, and intelligent static analysis.

Phase 1 establishes the rock-solid foundation: modular application factory, secure user authentication with password hashing, CSRF-protected forms, automated SQLite initialization via Flask CLI, a system health-check endpoint, and a sleek, responsive dark-theme dashboard.

---

## Architecture Overview

- **Frontend**: Clean HTML5, custom responsive CSS (dark-theme), vanilla JavaScript.
- **Backend**: Python Flask with Application Factory pattern (`create_app`).
- **Database**: SQLite with Flask-SQLAlchemy ORM.
- **Authentication**: Flask-Login session management with PBKDF2/Scrypt password hashing (`werkzeug.security`).
- **Security**: Flask-WTF CSRF token validation, HTTP-only session cookies, strict regex email validation, and open-redirect prevention.

---

## Directory Structure

```
ai-code-review/
├── app/
│   ├── __init__.py          # Application factory, CLI command (init-db) & /health route
│   ├── models.py            # User database model & Flask-Login loader
│   └── routes/
│       ├── __init__.py      # Routes package initialization
│       ├── auth.py          # Authentication handlers (register, login, logout)
│       └── dashboard.py     # Protected dashboard workspace routes
│
├── templates/
│   ├── base.html            # Core layout with navbar, alerts, CSRF tokens & footer
│   ├── auth/
│   │   ├── login.html       # Sign-in form (username or email + remember me)
│   │   └── register.html    # Account registration form (validated)
│   └── dashboard/
│       └── index.html       # Protected dashboard with metrics & module roadmap
│
├── static/
│   ├── css/
│   │   └── style.css        # Responsive dark-theme styling
│   └── js/
│       └── main.js          # Accidental double-submission prevention handler
│
├── run.py                   # Development server entrypoint (127.0.0.1:5000)
├── config.py                # Environment configuration loader
├── extensions.py            # SQLAlchemy, LoginManager, and CSRFProtect singletons
├── requirements.txt         # Pinned project dependencies
├── .env.example             # Template environment variables
├── .gitignore               # Ignored environments, cache & SQLite databases
└── README.md                # Project documentation and setup guide
```

---

## Quickstart Guide

### 1. Prerequisites
Ensure Python 3.10+ is installed on your system.

### 2. Create and Activate Virtual Environment

In Windows PowerShell:
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env`:
```powershell
Copy-Item .env.example .env
```

Generate a secure 32-byte secret key:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Open `.env` and set:
```env
SECRET_KEY=<paste_generated_key_here>
DATABASE_URL=
COOKIE_SECURE=false
GEMINI_API_KEY=
```

### 5. Initialize the SQLite Database
Run the custom Flask CLI command to create tables:
```powershell
flask --app run.py init-db
```
This generates the SQLite database schema inside `instance/code_review.db`.

### 6. Run the Application
```powershell
python run.py
```
Access the application in your browser at:
**http://127.0.0.1:5000**

---

## API & Route Reference

| Method | Endpoint | Description | Access |
|---|---|---|---|
| `GET` | `/health` | Application & database connectivity health-check | Public |
| `GET`, `POST` | `/auth/register` | New developer account creation (validated) | Public |
| `GET`, `POST` | `/auth/login` | Sign-in using username or email + password | Public |
| `POST` | `/auth/logout` | Session termination with CSRF validation | Authenticated |
| `GET` | `/` | Developer workspace dashboard & module roadmap | Authenticated (`@login_required`) |
| `POST` | `/api/assistant/chat` | AI programming assistant chat & code analysis (Gemini) | Public / API |

---

## Testing & Verification

Run the automated integration test suite:
```powershell
python -c "
import urllib.request, json
res = urllib.request.urlopen('http://127.0.0.1:5000/health')
print('Health Check Status:', res.getcode(), json.loads(res.read()))
"
```

---

## Project Roadmap

- [x] **Phase 1**: Authentication, Core Architecture & Security Hardening *(Complete)*
- [ ] **Phase 2**: In-browser Code Editor & Docker-isolated Online Compiler
- [ ] **Phase 3**: AI Code Review & Smart Debugging Engine
- [ ] **Phase 4**: Security & Vulnerability Scanner
- [ ] **Phase 5**: Automated Audit Reports & CI/CD Integrations
