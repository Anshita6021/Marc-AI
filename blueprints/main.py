from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from db import execute, query
from utils import company_required, log_activity

bp = Blueprint("main", __name__)


@bp.get("/")
def landing():
    return render_template("markai/landing.html")


@bp.get("/about")
def about():
    return redirect(url_for("main.landing"))


@bp.get("/demo")
def demo():
    if not current_app.config["DEMO_MODE"]:
        flash("Create an account to start your workspace.", "info")
        return redirect(url_for("auth.register"))
    demo_user = query(
        "SELECT id,role FROM users WHERE email=%s AND is_active=TRUE",
        (current_app.config["DEMO_USER_EMAIL"],), one=True,
    )
    if not demo_user or demo_user["role"] != "company_user":
        flash("Demo account is not seeded yet. Follow the setup steps to create it.", "error")
        return redirect(url_for("auth.register"))
    session.clear()
    session["user_id"] = demo_user["id"]
    category = request.args.get("category", "").strip()
    if category in {"hotel", "drinks", "apparel", "hampers"}:
        return redirect(url_for("studio.index", tab="campaign", category=category))
    return redirect(url_for("workspace.index"))


@bp.route("/settings", methods=["GET", "POST"])
@company_required
def settings():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        industry = request.form.get("industry", "").strip()
        market_area = request.form.get("market_area", "").strip()
        brand_voice = request.form.get("brand_voice", "").strip()
        target_audience = request.form.get("target_audience", "").strip()
        business_notes = request.form.get("business_notes", "").strip()
        brand_palette = request.form.get("brand_palette", "").strip()
        visual_notes = request.form.get("visual_notes", "").strip()
        if (
            not name or not industry or len(market_area) > 160
            or len(business_notes) > 4000 or len(brand_palette) > 255
            or len(visual_notes) > 2000
        ):
            flash("Check company details and keep business notes under 4,000, palette under 255, and visual notes under 2,000 characters.", "error")
        else:
            execute(
                """UPDATE companies SET name=%s,industry=%s,market_area=%s,brand_voice=%s,
                target_audience=%s,business_notes=%s,brand_palette=%s,visual_notes=%s WHERE id=%s""",
                (name, industry, market_area, brand_voice, target_audience, business_notes,
                 brand_palette, visual_notes, g.user["company_id"]),
            )
            log_activity(g.user["id"], "Updated brand profile", name)
            flash("Brand profile saved.", "success")
        return redirect(url_for("workspace.index", tab="brand"))
    return redirect(url_for("workspace.index", tab="brand"))
