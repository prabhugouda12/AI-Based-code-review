"""
app/routes/assistant.py
Compatibility wrapper delegating to app.routes.chat.
"""
from app.routes.chat import chat_bp as assistant_bp  # Re-export for compatibility
from app.routes.chat import handle_chat, api_health

__all__ = ["assistant_bp", "handle_chat", "api_health"]
