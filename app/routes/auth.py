import re
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
from flask_login import (
    current_user,
    login_user,
    logout_user
)
from sqlalchemy import or_
from extensions import db
from app.models import User

auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/auth"
)


def valid_email(email: str) -> bool:
    """Validate email address format."""
    return bool(
        re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email or ""
        )
    )


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle new user registration with input validation."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not 3 <= len(username) <= 40:
            flash("Username must be 3-40 characters.", "error")
        elif not valid_email(email):
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        elif User.query.filter(
            or_(
                User.username == username,
                User.email == email
            )
        ).first():
            flash("Username or email already exists.", "error")
        else:
            user = User(
                username=username,
                email=email
            )
            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            login_user(user)
            flash("Account created successfully.", "success")
            return redirect(url_for("dashboard.index"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login using username or email."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        identity = (
            request.form.get("identity", "").strip()
            or request.form.get("identifier", "").strip()
        )
        password = request.form.get("password", "")

        user = User.query.filter(
            or_(
                User.email == identity.lower(),
                User.username == identity
            )
        ).first()

        if user and user.check_password(password):
            login_user(
                user,
                remember=bool(request.form.get("remember"))
            )

            next_page = request.args.get("next")
            if (
                next_page
                and next_page.startswith("/")
                and not next_page.startswith("//")
            ):
                return redirect(next_page)

            return redirect(url_for("dashboard.index"))

        flash("Invalid username or password.", "error")

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Log out current user and redirect to login."""
    logout_user()
    flash("You have logged out successfully.", "info")
    return redirect(url_for("auth.login"))
