import csv
import io

from flask import Blueprint, Response, g, render_template, request, redirect, url_for, flash

from db import execute, query
from utils import company_required, log_activity

bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@bp.get("")
@company_required
def index():
    return redirect(url_for("workspace.index", tab="insights"))


@bp.post("/kpi")
@company_required
def add_kpi():
    campaign_id = request.form.get("campaign_id", type=int)
    campaign = query("SELECT id FROM campaigns WHERE id=%s AND company_id=%s", (campaign_id, g.user["company_id"]), one=True)
    values = []
    try:
        values = [int(request.form.get(key, "0")) for key in ("impressions", "clicks", "conversions")]
        if any(value < 0 for value in values) or values[1] > values[0]:
            raise ValueError
    except ValueError:
        flash("Use non-negative whole numbers, and keep clicks at or below impressions.", "error")
        return redirect(url_for("workspace.index", tab="insights"))
    if not campaign or not request.form.get("metric_date"):
        flash("Select a campaign and reporting date.", "error")
    else:
        execute(
            """INSERT INTO campaign_analytics
            (campaign_id,metric_date,impressions,clicks,conversions,notes)
            VALUES (%s,%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE impressions=VALUES(impressions),
            clicks=VALUES(clicks),conversions=VALUES(conversions),notes=VALUES(notes)""",
            (campaign_id, request.form["metric_date"], *values, request.form.get("notes", "").strip()),
        )
        log_activity(g.user["id"], "Logged campaign KPIs", "")
        flash("KPI entry saved or updated for that campaign and date.", "success")
    return redirect(url_for("workspace.index", tab="insights"))


@bp.get("/export.csv")
@company_required
def export_csv():
    rows = query(
        """SELECT c.title,a.metric_date,a.impressions,a.clicks,a.conversions,
        CASE WHEN a.impressions=0 THEN 0 ELSE ROUND(a.clicks*100/a.impressions,2) END AS ctr_percent,a.notes
        FROM campaign_analytics a JOIN campaigns c ON c.id=a.campaign_id
        WHERE c.company_id=%s ORDER BY a.metric_date DESC""",
        (g.user["company_id"],),
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Campaign", "Date", "Impressions", "Clicks", "Conversions", "CTR (%)", "Notes"])
    for row in rows:
        writer.writerow([row[key] for key in ("title", "metric_date", "impressions", "clicks", "conversions", "ctr_percent", "notes")])
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=marc-ai-analytics.csv"})
