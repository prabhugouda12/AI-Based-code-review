from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, jsonify, request, redirect, url_for, flash
from config import Config
from extensions import db, login_manager, csrf


def create_app(config_class=Config) -> Flask:
    """Application factory for AI CodeReview Pro."""
    root_dir = Path(__file__).resolve().parent.parent

    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=str(root_dir / 'templates'),
        static_folder=str(root_dir / 'static')
    )
    app.config.from_object(config_class)

    # Ensure instance directory exists
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access your dashboard."
    login_manager.login_message_category = "error"

    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/"):
            return jsonify({
                "success": False,
                "error": "Authentication required. Please log in.",
                "code": "UNAUTHORIZED"
            }), 401
        flash(login_manager.login_message, login_manager.login_message_category)
        return redirect(url_for(login_manager.login_view))

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.chat import chat_bp, api_health
    from app.routes.review import review_bp
    from app.routes.pdf import pdf_bp
    from app.routes.collab import collab_bp
    from app.routes.compilers import compilers_bp
    from app.routes.terminal import terminal_bp
    from app.routes.tools import tools_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(review_bp)
    app.register_blueprint(pdf_bp)
    app.register_blueprint(collab_bp)
    app.register_blueprint(compilers_bp)
    app.register_blueprint(terminal_bp)
    app.register_blueprint(tools_bp)

    # Exempt JSON API blueprints from CSRF
    csrf.exempt(chat_bp)
    csrf.exempt(review_bp)
    csrf.exempt(collab_bp)
    csrf.exempt(compilers_bp)
    csrf.exempt(terminal_bp)
    csrf.exempt(tools_bp)

    # Root /health alias delegating to comprehensive diagnostics
    @app.get("/health")
    def root_health():
        return api_health()

    # /api/detect-language alias delegating to LanguageDetector API
    @app.post("/api/detect-language")
    @csrf.exempt
    def root_detect_language():
        from app.routes.review import api_detect_language
        return api_detect_language()

    # Flask CLI command
    @app.cli.command("init-db")
    def init_db_command():
        """Initialize the SQLite database tables."""
        from app.models import User, ReviewSession, Comment  # noqa
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)
        db.create_all()
        print("✓ SQLite database initialized successfully at:")
        print(f"  {app.config['SQLALCHEMY_DATABASE_URI']}")

    # Auto-initialize tables
    with app.app_context():
        from app.models import User, ReviewSession, Comment  # noqa: F401
        db.create_all()

    return app
