"""
scratch/test_live_ai_review.py
Test POST /api/review/ with live Gemini AI enrichment.
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__) + "/.."))

from app import create_app
from extensions import db
from app.models import User

app = create_app()
app.config["TESTING"] = True
app.config["WTF_CSRF_ENABLED"] = False

with app.app_context():
    client = app.test_client()
    user = User.query.filter_by(username="eng_tester").first()
    if not user:
        user = User(username="eng_tester", email="eng_tester@example.com")
        user.set_password("Pass123!")
        db.session.add(user)
        db.session.commit()

    with client.session_transaction() as sess:
        sess["_user_id"] = str(user.id)
        sess["_fresh"] = True

    c_code = (
        "#include <stdio.h>\n"
        "#include <stdlib.h>\n\n"
        "int main() {\n"
        "    char *name = (char *)malloc(16);\n"
        "    printf(\"Enter name: \");\n"
        "    gets(name);\n"
        "    printf(\"Hello, %s\\n\", name);\n"
        "    return 0;\n"
        "}\n"
    )

    print("Sending live review request with C code...")
    res = client.post("/api/review/", json={"code": c_code, "language": "C"})
    assert res.status_code == 200, f"Failed: {res.status_code}, {res.get_data(as_text=True)}"
    data = res.get_json()
    result = data["result"]
    print(f"Review Success: {data['success']}")
    print(f"Overall Score: {result.get('overall_score')}/100 (Grade: {result.get('grade')})")
    print(f"AI Enriched: {result.get('ai_enriched')}")
    print(f"Summary: {result.get('summary')}")
    print(f"Errors Found: {len(result.get('errors_found', []))}")
    print(f"Security Vulnerabilities: {len(result.get('security_analysis', {}).get('vulnerabilities', []))}")
    print("\n✅ AI-enriched review completed successfully!")
