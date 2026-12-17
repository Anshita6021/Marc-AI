from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from db import execute, query
from services.ai_service import PROVIDER_LABELS, PROVIDERS, available_providers, generate_text
from utils import company_required, log_activity

bp = Blueprint("studio", __name__, url_prefix="/studio")
CONTENT_TYPES = (
    "Social Post", "Static Post", "Carousel Post", "Story", "Collage", "Flyer",
    "Image Post", "Ad Copy", "Email", "Blog Outline", "Brochure",
    "Presentation Outline", "Greeting", "Reel Script / Shot List", "Video Script / Caption",
)
TONES = ("Professional", "Friendly", "Bold", "Witty")
FORMAT_GUIDANCE = {
    "Story": "Write three labelled story frames for a vertical 9:16 layout, ending with one clear call to action.",
    "Collage": "Give a short visual layout direction, a headline, concise labels for the featured items, and a caption.",
    "Flyer": "Provide a headline, factual supporting details, an optional offer placeholder, and one clear call to action.",
    "Brochure": "Organize the copy into a cover, overview, key details, practical information, and contact/call-to-action sections.",
    "Presentation Outline": "Create a concise six-slide outline with one clear idea per slide and speaker notes where useful.",
    "Greeting": "Write a warm, concise greeting with an occasion placeholder if none was provided.",
    "Reel Script / Shot List": "Include a short hook, numbered shot cues, on-screen text, caption, and a music mood suggestion.",
}
CHANNELS = ("Instagram", "LinkedIn", "WhatsApp", "Email", "Ads", "Blog", "YouTube", "Facebook", "Other")
STATUSES = ("Draft", "Active", "Paused", "Completed")
PRODUCTS = {
    "hotel": {"name": "Stay & travel", "channel": "Instagram"},
    "drinks": {"name": "Food & drink", "channel": "Instagram"},
    "apparel": {"name": "Clothing & craft", "channel": "Instagram"},
    "hampers": {"name": "Gifting & hampers", "channel": "WhatsApp"},
}


@bp.route("", methods=["GET", "POST"])
@company_required
def index(tab=None, campaign_id=None):
    tab = request.args.get("tab", tab or "campaign")
    if tab not in {"campaign", "content"}:
        tab = "campaign"
    company_id = g.user["company_id"]
    campaign = None
    result = None
    category = request.form.get("product_category", "") if request.method == "POST" else request.args.get("category", "")
    if category not in PRODUCTS:
        category = ""
    campaign_id = request.values.get("campaign_id", type=int) or campaign_id
    if campaign_id:
        campaign = query(
            "SELECT * FROM campaigns WHERE id=%s AND company_id=%s",
            (campaign_id, company_id), one=True,
        )
        if not campaign:
            abort(404)

    campaigns = query(
        """SELECT id,title,goal FROM campaigns
        WHERE company_id=%s AND status!='Archived' ORDER BY title""",
        (company_id,),
    )
    providers = available_providers()

    if request.method == "POST":
        task = request.form.get("task", "generate" if tab == "content" else "campaign")
        if task == "campaign":
            title = request.form.get("title", "").strip()
            goal = request.form.get("goal", "").strip()
            channel = request.form.get("channel", "")
            status = request.form.get("status", "Draft")
            start = request.form.get("start_date") or None
            end = request.form.get("end_date") or None
            budget_note = request.form.get("budget_note", "").strip()
            try:
                start_date = date.fromisoformat(start) if start else None
                end_date = date.fromisoformat(end) if end else None
            except ValueError:
                start_date = end_date = None
                flash("Enter valid start and end dates.", "error")
            else:
                if (
                    not title or len(title) > 180 or not goal or len(goal) > 5000
                    or len(budget_note) > 255 or channel not in CHANNELS
                    or status not in STATUSES
                ):
                    flash("Add a title and goal, and choose a valid channel and status.", "error")
                elif start_date and end_date and end_date < start_date:
                    flash("End date must be on or after start date.", "error")
                elif campaign:
                    execute(
                        """UPDATE campaigns SET title=%s,goal=%s,channel=%s,status=%s,
                        start_date=%s,end_date=%s,budget_note=%s
                        WHERE id=%s AND company_id=%s""",
                        (title, goal, channel, status, start, end, budget_note, campaign_id, company_id),
                    )
                    log_activity(g.user["id"], "Updated campaign", title)
                    return redirect(url_for("workspace.index", tab="campaigns"))
                else:
                    execute(
                        """INSERT INTO campaigns
                        (company_id,title,goal,channel,status,start_date,end_date,budget_note)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (company_id, title, goal, channel, status, start, end, budget_note),
                    )
                    log_activity(g.user["id"], "Created campaign", title)
                    flash("Campaign plan saved. You can refine it anytime.", "success")
                    return redirect(url_for("workspace.index", tab="campaigns"))
            tab = "campaign"
        elif task == "generate":
            content_type = request.form.get("content_type", "")
            tone = request.form.get("tone", "")
            provider = request.form.get("provider", "")
            selected_campaign_id = request.form.get("selected_campaign_id") or request.form.get("campaign_id") or None
            brief = request.form.get("brief", "").strip()
            selected_campaign = None
            if selected_campaign_id:
                selected_campaign = query(
                    """SELECT id,title,goal FROM campaigns
                    WHERE id=%s AND company_id=%s""",
                    (selected_campaign_id, company_id), one=True,
                )
            if (
                content_type not in CONTENT_TYPES or tone not in TONES
                or provider not in PROVIDERS
                or (selected_campaign_id and not selected_campaign)
                or len(brief) > 4000
            ):
                flash("Check the content type, tone, AI model, and campaign selection.", "error")
                tab = "content"
            else:
                company_profile = query(
                    """SELECT name,industry,brand_voice,target_audience,market_area,business_notes,brand_palette,visual_notes
                    FROM companies WHERE id=%s""",
                    (company_id,), one=True,
                )
                prompt = (
                    f"Create one {content_type.lower()} in a {tone.lower()} tone for "
                    f"{company_profile['name']}, a company in {company_profile['industry']}. "
                    f"Brand voice: {company_profile['brand_voice'] or 'clear, helpful, and credible'}. "
                    f"Target audience: {company_profile['target_audience'] or 'general customers'}. "
                    f"Primary market: {company_profile['market_area'] or 'India'}. "
                    f"Business notes: {company_profile['business_notes'] or 'none provided'}. "
                    f"Brand palette: {company_profile['brand_palette'] or 'none provided'}. "
                    f"Visual direction: {company_profile['visual_notes'] or 'none provided'}. "
                    f"Campaign: {selected_campaign['title'] if selected_campaign else 'standalone content'}. "
                    f"Campaign goal: {selected_campaign['goal'] if selected_campaign else 'build awareness and encourage a relevant next step'}. "
                    "The brief may cover any product, service, or industry, in any country; do not assume it is "
                    "home decor, hospitality, or limited to India. Offer relevant, testable marketing ideas without "
                    "claiming unverified demand or market size. For health or medical topics, do not diagnose or "
                    "promise treatment or outcomes. For agriculture, do not promise yields or product results. "
                    "Use only claims supported by the supplied facts, and flag regulated claims for local review. "
                    "Make the result specific but do not invent facts, statistics, offers, or guarantees. "
                    f"{FORMAT_GUIDANCE.get(content_type, '')} "
                    "Include practical keywords and 5 relevant hashtags. For a video script, include shot cues, "
                    "a caption, and a music mood suggestion; do not quote song lyrics or invent music licensing. "
                    "For a carousel, write exactly five clearly labelled slides. For an image post, include a short "
                    "overlay headline and caption.\n\nBrief:"
                    + brief
                )
                try:
                    output, model_used = generate_text(provider, prompt)
                    content_id = execute(
                        """INSERT INTO generated_content
                        (company_id,campaign_id,content_type,model_used,prompt_used,output_text)
                        VALUES (%s,%s,%s,%s,%s,%s)""",
                        (
                            company_id, selected_campaign["id"] if selected_campaign else None,
                            content_type, model_used, prompt, output,
                        ),
                    )
                    log_activity(g.user["id"], "Generated content", f"{content_type} · {model_used}")
                    result = {
                        "id": content_id, "text": output, "model": model_used,
                        "content_type": content_type,
                    }
                    flash("Draft saved to your content library.", "success")
                except RuntimeError as exc:
                    flash(str(exc), "error")
                tab = "content"
        else:
            abort(400, description="Choose a campaign or content task.")

    return render_template(
        "markai/studio.html", tab=tab, campaign=campaign, result=result,
        campaigns=campaigns, providers=providers, content_types=CONTENT_TYPES,
        tones=TONES, channels=CHANNELS, statuses=STATUSES, provider_labels=PROVIDER_LABELS,
        products=PRODUCTS, category=category,
        brand_palette=(query("SELECT brand_palette FROM companies WHERE id=%s", (company_id,), one=True) or {}).get("brand_palette") or "",
    )
