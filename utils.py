from functools import wraps

from flask import abort, flash, g, redirect, url_for

from db import execute


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def company_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "company_user" or not g.user["company_id"]:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def log_activity(user_id, action, details=""):
    execute(
        "INSERT INTO activity_logs (user_id, action, details) VALUES (%s, %s, %s)",
        (user_id, action, details[:500]),
    )
