from datetime import datetime, timezone
import json
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db, login_manager


class User(UserMixin, db.Model):
    """User account model for developer authentication."""
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    reviews = db.relationship('ReviewSession', backref='author', lazy='dynamic',
                              cascade='all, delete-orphan')

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f'<User id={self.id} username={self.username}>'


class ReviewSession(db.Model):
    """Stores every AI review session for history and PDF export."""
    __tablename__ = 'review_session'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False, default='Untitled Review')
    language = db.Column(db.String(50), nullable=False, default='Unknown')
    feature_type = db.Column(db.String(50), nullable=False, default='full_review')
    code_snippet = db.Column(db.Text, nullable=True)
    result_json = db.Column(db.Text, nullable=True)   # JSON string
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    comments = db.relationship('Comment', backref='review', lazy='dynamic',
                               cascade='all, delete-orphan')

    def set_result(self, data: dict) -> None:
        self.result_json = json.dumps(data, ensure_ascii=False)

    def get_result(self) -> dict:
        if not self.result_json:
            return {}
        try:
            return json.loads(self.result_json)
        except (ValueError, TypeError):
            return {}

    @property
    def summary(self) -> str:
        """Short human-readable label for sidebar history."""
        snippet = (self.code_snippet or '').strip()[:40]
        return snippet if snippet else self.title

    def __repr__(self) -> str:
        return f'<ReviewSession id={self.id} feature={self.feature_type}>'


class Comment(db.Model):
    """Collaborative code-review comment on a ReviewSession."""
    __tablename__ = 'comment'

    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.Integer, db.ForeignKey('review_session.id'),
                          nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    line_number = db.Column(db.Integer, nullable=True)
    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    commenter = db.relationship('User', backref=db.backref('comments', cascade='all, delete-orphan'))

    def __repr__(self) -> str:
        return f'<Comment id={self.id} review={self.review_id}>'


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None
