import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from werkzeug.security import generate_password_hash

from app import app
from db import execute, query


def seed():
    with app.app_context():
        today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        admin_email = os.getenv("SEED_ADMIN_EMAIL", "admin@marcai.local").strip().lower()
        admin_password = os.getenv("SEED_ADMIN_PASSWORD", "ChangeMe123!")
        demo_email = os.getenv("SEED_DEMO_EMAIL", "demo@marcai.local").strip().lower()
        demo_password = os.getenv("SEED_DEMO_PASSWORD", "DemoPass123!")

        if not query("SELECT id FROM users WHERE email=%s", (admin_email,), one=True):
            execute(
                "INSERT INTO users (company_id,name,email,password_hash,role) VALUES (NULL,%s,%s,%s,'admin')",
                ("Marc AI Admin", admin_email, generate_password_hash(admin_password)),
            )

        demo_user = query("SELECT id,company_id,name FROM users WHERE email=%s", (demo_email,), one=True)
        company = None
        if demo_user and demo_user["company_id"]:
            company = {"id": demo_user["company_id"]}
        if not company:
            company = query("SELECT id FROM companies WHERE name=%s", ("Demo Business",), one=True)
        if company:
            company_id = company["id"]
            execute(
                """UPDATE companies SET name=%s,industry=%s,market_area=%s,brand_voice=%s,
                target_audience=%s,business_notes=%s,brand_palette=%s,visual_notes=%s
                WHERE id=%s""",
                (
                    "Demo Business",
                    "Local business",
                    "Any city, district, state, or country",
                    "Friendly, clear, and specific to the business.",
                    "People most likely to benefit from the business, as described in each brief.",
                    "Use each campaign brief as the source of truth. Do not invent product, service, or location claims.",
                    "#007ACC, #18D8FF, #E5F4FA",
                    "Bright, calm aqua and blue accents with clear contrast. Adapt imagery and brand details to each brief.",
                    company_id,
                ),
            )
        else:
            company_id = execute(
                """INSERT INTO companies
                (name,industry,market_area,brand_voice,target_audience,business_notes,brand_palette,visual_notes)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    "Demo Business",
                    "Local business",
                    "Any city, district, state, or country",
                    "Friendly, clear, and specific to the business.",
                    "People most likely to benefit from the business, as described in each brief.",
                    "Use each campaign brief as the source of truth. Do not invent product, service, or location claims.",
                    "#007ACC, #18D8FF, #E5F4FA",
                    "Bright, calm aqua and blue accents with clear contrast. Adapt imagery and brand details to each brief.",
                ),
            )

        if not demo_user:
            execute(
                "INSERT INTO users (company_id,name,email,password_hash,role) VALUES (%s,%s,%s,%s,'company_user')",
                (company_id, "Demo CEO", demo_email, generate_password_hash(demo_password)),
            )
        elif demo_user["name"] == "Maya Chen":
            execute("UPDATE users SET name=%s WHERE id=%s", ("Demo CEO", demo_user["id"]))

        sample_campaigns = [
            ("Neighbourhood introduction", "Introduce a product, service, or experience to the right local audience.", "Instagram", "Active", -2, 10, "Small test budget"),
            ("A useful weekend moment", "Test a relevant event, offer, or experience with a focused audience.", "WhatsApp", "Active", 5, 24, "Optional planning note"),
            ("Answers people look for", "Share helpful, accurate information about the business.", "Blog", "Draft", 14, 35, "Organic content"),
        ]
        campaign_ids = []
        for title, goal, channel, status, start_offset, end_offset, budget in sample_campaigns:
            existing = query(
                "SELECT id FROM campaigns WHERE company_id=%s AND title=%s",
                (company_id, title), one=True,
            )
            if existing:
                campaign_id = existing["id"]
            else:
                campaign_id = execute(
                    """INSERT INTO campaigns
                    (company_id,title,goal,channel,status,start_date,end_date,budget_note)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (company_id, title, goal, channel, status, today + timedelta(days=start_offset),
                     today + timedelta(days=end_offset), budget),
                )
            campaign_ids.append(campaign_id)

        for offset, campaign_id in enumerate(campaign_ids[:2]):
            metric_day = today - timedelta(days=offset)
            execute(
                """INSERT INTO campaign_analytics
                (campaign_id,metric_date,impressions,clicks,conversions,notes)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE impressions=VALUES(impressions),
                clicks=VALUES(clicks),conversions=VALUES(conversions),notes=VALUES(notes)""",
                (campaign_id, metric_day, 1860 - offset * 420, 142 - offset * 31, 24 - offset * 5, "Demo figures for layout preview."),
            )

        demo_user = query("SELECT id FROM users WHERE email=%s", (demo_email,), one=True)
        content_exists = query(
            "SELECT id,model_used FROM generated_content WHERE company_id=%s ORDER BY id LIMIT 1",
            (company_id,), one=True,
        )
        if not content_exists:
            execute(
                """INSERT INTO generated_content
                (company_id,campaign_id,content_type,model_used,prompt_used,output_text,is_favorite)
                VALUES (%s,%s,%s,%s,%s,%s,TRUE)""",
                (
                    company_id, campaign_ids[0], "Social Post", "Demo draft · no API key",
                    "A seeded example for a general local-business campaign.",
                    "A good idea starts with understanding what people need. Share one useful detail about your product, service, or experience, then invite your audience to ask a question or take the next step.",
                ),
            )
        elif content_exists["model_used"] == "Marc AI demo":
            execute(
                """UPDATE generated_content SET campaign_id=%s,content_type=%s,
                model_used=%s,prompt_used=%s,output_text=%s,is_favorite=TRUE WHERE id=%s""",
                (
                    campaign_ids[0], "Social Post", "Demo draft · no API key",
                    "A seeded example for a general local-business campaign.",
                    "A good idea starts with understanding what people need. Share one useful detail about your product, service, or experience, then invite your audience to ask a question or take the next step.",
                    content_exists["id"],
                ),
            )

        if not query(
            "SELECT id FROM assistant_messages WHERE company_id=%s AND user_id=%s LIMIT 1",
            (company_id, demo_user["id"]), one=True,
        ):
            execute(
                """INSERT INTO assistant_messages (company_id,user_id,role,message)
                VALUES (%s,%s,'user',%s),(%s,%s,'assistant',%s)""",
                (
                    company_id, demo_user["id"],
                    "Can you suggest a simple Instagram launch plan for a new product or service?",
                    company_id, demo_user["id"],
                    "Try a simple three-post rhythm: introduce what you offer, show one real use or customer moment, then invite people to ask a question or take the next step. Keep each post focused on one verified detail and treat replies, visits, and clicks as signals—not promises.",
                ),
            )

        demo_activity = (
            ("Prepared a local business campaign", "Instagram · planning underway"),
            ("Added a weekend promotion idea", "A useful moment for the audience"),
            ("Saved a sample social draft", "Ready to edit in your content library"),
        )
        for action, details in demo_activity:
            if not query(
                "SELECT id FROM activity_logs WHERE user_id=%s AND action=%s LIMIT 1",
                (demo_user["id"], action), one=True,
            ):
                execute(
                    "INSERT INTO activity_logs (user_id,action,details) VALUES (%s,%s,%s)",
                    (demo_user["id"], action, details),
                )
        print(f"Seeded Marc AI. Admin: {admin_email}; demo company user: {demo_email}; demo user id: {demo_user['id']}.")


if __name__ == "__main__":
    seed()
