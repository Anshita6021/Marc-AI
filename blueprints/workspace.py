import csv
import io
from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import Blueprint, Response, g, render_template, request

from db import query
from utils import company_required

bp = Blueprint("workspace", __name__, url_prefix="/workspace")
TABS = ("overview", "campaigns", "insights", "library", "brand")
STATUSES = ("Draft", "Active", "Paused", "Completed", "Archived")


@bp.get("")
@company_required
def index():
    tab = request.args.get("tab", "overview")
    if tab == "assistant":
        tab = "overview"
    if tab not in TABS:
        tab = "overview"
    company_id = g.user["company_id"]
    data = {"tab": tab, "tabs": TABS}

    if tab == "overview":
        data["stats"] = query(
            """SELECT COUNT(*) AS campaigns,SUM(status='Active') AS active_campaigns
            FROM campaigns WHERE company_id=%s""",
            (company_id,), one=True,
        )
        data["generated"] = query(
            "SELECT COUNT(*) AS total FROM generated_content WHERE company_id=%s",
            (company_id,), one=True,
        )["total"]
        data["recent"] = query(
            """SELECT a.action,a.details,a.created_at,u.name
            FROM activity_logs a JOIN users u ON u.id=a.user_id
            WHERE u.company_id=%s ORDER BY a.created_at DESC LIMIT 6""",
            (company_id,),
        )
        data["featured"] = query(
            """SELECT id,title,channel,status FROM campaigns
            WHERE company_id=%s AND status='Active' ORDER BY start_date IS NULL,start_date LIMIT 1""",
            (company_id,), one=True,
        )
    elif tab == "campaigns":
        search = request.args.get("q", "").strip()
        status = request.args.get("status", "")
        sql = "SELECT * FROM campaigns WHERE company_id=%s"
        params = [company_id]
        if search:
            sql += " AND (title LIKE %s OR goal LIKE %s)"
            params.extend([f"%{search}%", f"%{search}%"])
        if status in STATUSES:
            sql += " AND status=%s"
            params.append(status)
        data["campaigns"] = query(sql + " ORDER BY COALESCE(start_date,created_at) DESC", tuple(params))
        data["statuses"] = STATUSES
        data["upcoming"] = query(
            """SELECT id,title,start_date FROM campaigns
            WHERE company_id=%s AND start_date>=CURDATE() AND status NOT IN ('Archived','Completed')
            ORDER BY start_date LIMIT 3""",
            (company_id,),
        )
    elif tab == "insights":
        data["status_rows"] = query(
            "SELECT status,COUNT(*) AS total FROM campaigns WHERE company_id=%s GROUP BY status",
            (company_id,),
        )
        data["channel_rows"] = query(
            "SELECT channel,COUNT(*) AS total FROM campaigns WHERE company_id=%s GROUP BY channel",
            (company_id,),
        )
        today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        months = []
        month_index = today.year * 12 + today.month - 1
        for offset in range(5, -1, -1):
            year, month = divmod(month_index - offset, 12)
            months.append(date(year, month + 1, 1))
        following_month_index = month_index + 1
        following_year, following_month = divmod(following_month_index, 12)
        counts = query(
            """SELECT DATE_FORMAT(created_at,'%%Y-%%m') AS period,COUNT(*) AS total
            FROM generated_content
            WHERE company_id=%s AND created_at >= %s AND created_at < %s
            GROUP BY period ORDER BY period""",
            (company_id, months[0], date(following_year, following_month + 1, 1)),
        )
        count_by_month = {row["period"]: int(row["total"]) for row in counts}
        data["content_rows"] = [
            {"period": month.strftime("%b %Y"), "total": count_by_month.get(month.strftime("%Y-%m"), 0)}
            for month in months
        ]
        data["kpis"] = query(
            """SELECT COALESCE(SUM(a.impressions),0) AS impressions,
            COALESCE(SUM(a.clicks),0) AS clicks,COALESCE(SUM(a.conversions),0) AS conversions
            FROM campaign_analytics a JOIN campaigns c ON c.id=a.campaign_id
            WHERE c.company_id=%s""",
            (company_id,), one=True,
        )
        data["campaigns"] = query(
            "SELECT id,title FROM campaigns WHERE company_id=%s ORDER BY title",
            (company_id,),
        )
    elif tab == "library":
        search = request.args.get("q", "").strip()
        favorite = request.args.get("favorite", "")
        sql = "SELECT * FROM generated_content WHERE company_id=%s"
        params = [company_id]
        if search:
            sql += " AND (output_text LIKE %s OR content_type LIKE %s)"
            params.extend([f"%{search}%", f"%{search}%"])
        if favorite == "1":
            sql += " AND is_favorite=1"
        data["content"] = query(sql + " ORDER BY created_at DESC LIMIT 100", tuple(params))
    else:
        data["company"] = query(
            "SELECT * FROM companies WHERE id=%s", (company_id,), one=True,
        )

    return render_template("markai/workspace.html", **data)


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
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=marc-ai-analytics.csv"},
    )
