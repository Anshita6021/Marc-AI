import csv
import io
from datetime import date

from flask import Blueprint, Response, flash, g, redirect, render_template, request, url_for

from db import execute, query
from utils import company_required, log_activity

bp = Blueprint("campaigns", __name__, url_prefix="/campaigns")
STATUSES = ("Draft", "Active", "Paused", "Completed", "Archived")
CHANNELS = ("Instagram", "LinkedIn", "WhatsApp", "Email", "Ads", "Blog", "YouTube", "Facebook", "Other")


def owned_campaign(campaign_id):
    return query(
        "SELECT * FROM campaigns WHERE id=%s AND company_id=%s",
        (campaign_id, g.user["company_id"]), one=True,
    )


@bp.get("")
@company_required
def index():
    return redirect(url_for("workspace.index", tab="campaigns", **request.args.to_dict()))


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:campaign_id>/edit", methods=["GET", "POST"])
@company_required
def edit(campaign_id=None):
    if request.method == "POST":
        from blueprints.studio import index as studio_index
        return studio_index(campaign_id=campaign_id)
    target = url_for("studio.index", tab="campaign", campaign_id=campaign_id) if campaign_id else url_for("studio.index", tab="campaign")
    return redirect(target)


@bp.post("/<int:campaign_id>/archive")
@company_required
def archive(campaign_id):
    campaign = owned_campaign(campaign_id)
    if not campaign:
        from flask import abort
        abort(404)
    execute("UPDATE campaigns SET status='Archived' WHERE id=%s AND company_id=%s", (campaign_id, g.user["company_id"]))
    log_activity(g.user["id"], "Archived campaign", campaign["title"])
    return redirect(url_for("workspace.index", tab="campaigns"))


@bp.post("/<int:campaign_id>/delete")
@company_required
def delete(campaign_id):
    campaign = owned_campaign(campaign_id)
    if not campaign:
        from flask import abort
        abort(404)
    execute("DELETE FROM campaigns WHERE id=%s AND company_id=%s", (campaign_id, g.user["company_id"]))
    log_activity(g.user["id"], "Deleted campaign", campaign["title"])
    return redirect(url_for("workspace.index", tab="campaigns"))


@bp.get("/export.csv")
@company_required
def export_csv():
    campaigns = query("SELECT title,goal,channel,status,start_date,end_date,budget_note,created_at FROM campaigns WHERE company_id=%s ORDER BY created_at DESC", (g.user["company_id"],))
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Title", "Goal", "Channel", "Status", "Start date", "End date", "Budget note", "Created"])
    for campaign in campaigns:
        writer.writerow([campaign[key] for key in ("title", "goal", "channel", "status", "start_date", "end_date", "budget_note", "created_at")])
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=marc-ai-campaigns.csv"})
