import hmac
import secrets
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, abort, g, request, session
from dotenv import load_dotenv

load_dotenv()

from config import Config
from db import query
from services.ai_service import PROVIDER_LABELS, available_providers
from blueprints import register_blueprints


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    @app.before_request
    def load_current_user():
        session.setdefault("csrf_token", secrets.token_urlsafe(32))
        if request.method == "POST":
            submitted_token = request.form.get("csrf_token", "")
            if not hmac.compare_digest(session["csrf_token"], submitted_token):
                abort(400, description="Form expired or invalid. Reload the page and try again.")
        user_id = session.get("user_id")
        g.user = query(
            """SELECT u.id,u.company_id,u.name,u.email,u.role,u.is_active,
            c.name AS company_name,c.industry FROM users u
            LEFT JOIN companies c ON c.id=u.company_id WHERE u.id=%s""",
            (user_id,),
            one=True,
        ) if user_id else None
        if g.user and not g.user["is_active"]:
            session.clear()
            g.user = None

    @app.context_processor
    def inject_csrf_token():
        return {
            "csrf_token": session.get("csrf_token", ""),
            "now": datetime.now(ZoneInfo("Asia/Kolkata")),
        }

    @app.context_processor
    def inject_mybot_context():
        if not g.user or g.user["role"] != "company_user":
            return {"mybot_messages": [], "mybot_providers": {}, "mybot_provider_labels": PROVIDER_LABELS}
        messages = query(
            """SELECT role,message,created_at FROM assistant_messages
            WHERE company_id=%s AND user_id=%s ORDER BY id DESC LIMIT 8""",
            (g.user["company_id"], g.user["id"]),
        )
        return {
            "mybot_messages": list(reversed(messages)),
            "mybot_providers": available_providers(),
            "mybot_provider_labels": PROVIDER_LABELS,
        }

    register_blueprints(app)
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
