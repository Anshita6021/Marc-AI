from flask import Blueprint, flash, g, redirect, render_template, url_for

from db import execute, query
from utils import admin_required, log_activity

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.get("")
@admin_required
def index():
    stats = {
        "companies": query("SELECT COUNT(*) AS n FROM companies", one=True)["n"],
        "campaigns": query("SELECT COUNT(*) AS n FROM campaigns", one=True)["n"],
        "content": query("SELECT COUNT(*) AS n FROM generated_content", one=True)["n"],
    }
    users = query(
        """SELECT u.id,u.name,u.email,u.role,u.is_active,c.name AS company_name
        FROM users u LEFT JOIN companies c ON c.id=u.company_id ORDER BY u.created_at DESC"""
    )
    activity = query(
        """SELECT a.action,a.details,a.created_at,u.name,u.email
        FROM activity_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.created_at DESC LIMIT 20"""
    )
    return render_template("markai/admin.html", stats=stats, users=users, activity=activity)


@bp.post("/users/<int:user_id>/toggle")
@admin_required
def toggle_user(user_id):
    if user_id == g.user["id"]:
        flash("You cannot disable your own admin account.", "error")
    else:
        user = query("SELECT id,name,is_active FROM users WHERE id=%s", (user_id,), one=True)
        if not user:
            from flask import abort
            abort(404)
        execute("UPDATE users SET is_active=NOT is_active WHERE id=%s", (user_id,))
        log_activity(g.user["id"], "Changed user access", user["name"])
        flash("Account access updated.", "success")
    return redirect(url_for("admin.index"))
