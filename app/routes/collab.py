"""
app/routes/collab.py
Collaborative review comments on saved ReviewSessions.
POST   /api/collab/<session_id>/comment  — add a comment
GET    /api/collab/<session_id>/comments — list comments
DELETE /api/collab/comment/<comment_id> — delete own comment
"""
import logging
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from app.models import ReviewSession, Comment

collab_bp = Blueprint("collab", __name__, url_prefix="/api/collab")
logger = logging.getLogger(__name__)

MAX_COMMENT_LENGTH = 2000


@collab_bp.post("/<int:session_id>/comment")
@login_required
def add_comment(session_id: int):
    s = db.session.get(ReviewSession, session_id)
    if not s or s.user_id != current_user.id:
        return jsonify({"success": False, "error": "Session not found."}), 404

    data = request.get_json(silent=True) or {}
    content = (data.get("content") or "").strip()
    line_number = data.get("line_number")

    if not content:
        return jsonify({"success": False, "error": "Comment content is required."}), 400
    if len(content) > MAX_COMMENT_LENGTH:
        return jsonify({"success": False, "error": "Comment too long."}), 400

    if line_number is not None:
        try:
            line_number = int(line_number)
        except (ValueError, TypeError):
            line_number = None

    comment = Comment(
        review_id=session_id,
        user_id=current_user.id,
        content=content,
        line_number=line_number,
    )
    db.session.add(comment)
    db.session.commit()

    return jsonify({
        "success": True,
        "comment": {
            "id": comment.id,
            "content": comment.content,
            "line_number": comment.line_number,
            "author": current_user.username,
            "created_at": comment.created_at.strftime("%b %d, %H:%M"),
        }
    }), 201


@collab_bp.get("/<int:session_id>/comments")
@login_required
def list_comments(session_id: int):
    s = db.session.get(ReviewSession, session_id)
    if not s or s.user_id != current_user.id:
        return jsonify({"success": False, "error": "Session not found."}), 404

    comments = (
        Comment.query
        .filter_by(review_id=session_id)
        .order_by(Comment.created_at.asc())
        .all()
    )
    return jsonify({
        "success": True,
        "comments": [
            {
                "id": c.id,
                "content": c.content,
                "line_number": c.line_number,
                "author": c.commenter.username if c.commenter else "unknown",
                "created_at": c.created_at.strftime("%b %d, %H:%M"),
            }
            for c in comments
        ]
    }), 200


@collab_bp.delete("/comment/<int:comment_id>")
@login_required
def delete_comment(comment_id: int):
    c = db.session.get(Comment, comment_id)
    if not c or c.user_id != current_user.id:
        return jsonify({"success": False, "error": "Not found."}), 404
    db.session.delete(c)
    db.session.commit()
    return jsonify({"success": True}), 200
