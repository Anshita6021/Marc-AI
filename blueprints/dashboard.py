from flask import Blueprint, redirect, url_for

from utils import company_required

bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@bp.get("")
@company_required
def index():
    return redirect(url_for("workspace.index"))
