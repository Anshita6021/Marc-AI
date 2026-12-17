import re

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from db import execute, query, transaction
from utils import log_activity

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        company_name = request.form.get("company_name", "").strip()
        industry = request.form.get("industry", "").strip()
        market_area = request.form.get("market_area", "").strip()
        voice = request.form.get("brand_voice", "").strip()
        audience = request.form.get("target_audience", "").strip()
        business_notes = request.form.get("business_notes", "").strip()
        brand_palette = request.form.get("brand_palette", "").strip()
        visual_notes = request.form.get("visual_notes", "").strip()
        valid_email = re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        if (
            not all((name, email, company_name, industry))
            or not valid_email
            or len(password) < 10
            or len(password) > 128
            or len(name) > 100
            or len(email) > 190
            or len(company_name) > 150
            or len(industry) > 100
            or len(market_area) > 160
            or len(business_notes) > 4000
            or len(brand_palette) > 255
            or len(visual_notes) > 2000
        ):
            flash("Enter valid account details. Passwords must be 10–128 characters.", "error")
        else:
            try:
                with transaction() as connection:
                    cursor = connection.cursor()
                    cursor.execute(
                        """INSERT INTO companies
                        (name,industry,market_area,brand_voice,target_audience,business_notes,brand_palette,visual_notes)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (company_name, industry, market_area, voice, audience, business_notes, brand_palette, visual_notes),
                    )
                    company_id = cursor.lastrowid
                    cursor.execute(
                        "INSERT INTO users (company_id, name, email, password_hash, role) VALUES (%s,%s,%s,%s,'company_user')",
                        (company_id, name, email, generate_password_hash(password)),
                    )
                    user_id = cursor.lastrowid
                    cursor.close()
                session.clear()
                session["user_id"] = user_id
                log_activity(user_id, "Created company account", company_name)
                return redirect(url_for("workspace.index"))
            except IntegrityError:
                flash("An account with that email already exists.", "error")
    return render_template("markai/auth.html", mode="register")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = query("SELECT * FROM users WHERE email=%s", (request.form.get("email", "").strip().lower(),), one=True)
        password = request.form.get("password", "")
        if user and user["is_active"] and len(password) <= 128 and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            log_activity(user["id"], "Signed in")
            return redirect(url_for("admin.index" if user["role"] == "admin" else "workspace.index"))
        flash("Email or password is incorrect, or this account is disabled.", "error")
    return render_template("markai/auth.html", mode="login")


@bp.post("/logout")
def logout():
    session.clear()
    flash("You have signed out.", "success")
    return redirect(url_for("main.landing"))
