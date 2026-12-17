import pytest
from zoneinfo import ZoneInfo

from app import create_app
from services import ai_service


def test_public_landing_and_about_entry_are_available_without_database(monkeypatch):
    monkeypatch.setattr("app.query", lambda *args, **kwargs: None)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
    client = app.test_client()

    landing = client.get("/")
    about = client.get("/about")

    assert landing.status_code == 200
    assert b"Marc AI" in landing.data
    assert b"Make good ideas" in landing.data
    assert b'id="about-marc-ai"' in landing.data
    assert about.status_code == 302
    assert about.headers["Location"] == "/"


def test_public_landing_routes_to_registration_when_demo_is_disabled(monkeypatch):
    monkeypatch.setattr("app.query", lambda *args, **kwargs: None)
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-key",
        "DEMO_MODE": False,
    })
    client = app.test_client()

    landing = client.get("/")
    demo = client.get("/demo")

    assert landing.status_code == 200
    assert b'href="/auth/register"' in landing.data
    assert b"Create account" in landing.data
    assert b"Explore the demo" not in landing.data
    assert demo.status_code == 302
    assert demo.headers["Location"] == "/auth/register"


def test_request_clock_uses_india_local_time(monkeypatch):
    monkeypatch.setattr("app.query", lambda *args, **kwargs: None)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})

    with app.test_request_context("/"):
        app.preprocess_request()
        context = {}
        app.update_template_context(context)

    assert context["now"].tzinfo == ZoneInfo("Asia/Kolkata")


def test_signed_in_marc_ai_link_opens_public_cover_page(monkeypatch):
    active_user = {
        "id": 3, "company_id": 2, "name": "Demo User", "email": "demo@example.test",
        "role": "company_user", "is_active": 1, "company_name": "Demo Co", "industry": "Retail",
    }
    monkeypatch.setattr(
        "app.query",
        lambda sql, *args, **kwargs: [] if "assistant_messages" in sql else active_user,
    )
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = active_user["id"]

    response = client.get("/")

    assert response.status_code == 200
    assert b'<body class="public-shell landing-page">' in response.data
    assert b'Open workspace' in response.data
    assert b'href="/studio?' in response.data
    assert b'category=hotel' in response.data
    assert b'class="sidebar"' not in response.data


def test_demo_entry_opens_selected_campaign_studio(monkeypatch):
    monkeypatch.setattr("app.query", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        "blueprints.main.query",
        lambda *args, **kwargs: {"id": 7, "role": "company_user"},
    )
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key", "DEMO_MODE": True})

    response = app.test_client().get("/demo?category=drinks")

    assert response.status_code == 302
    assert response.headers["Location"] == "/studio?tab=campaign&category=drinks"


def test_legacy_company_pages_redirect_to_three_primary_screens(monkeypatch):
    active_user = {
        "id": 3, "company_id": 2, "name": "Demo User", "email": "demo@example.test",
        "role": "company_user", "is_active": 1, "company_name": "Demo Co", "industry": "Retail",
    }
    monkeypatch.setattr("app.query", lambda *args, **kwargs: active_user)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = active_user["id"]

    expected = {
        "/dashboard": "/workspace",
        "/campaigns?status=Active": "/workspace?tab=campaigns&status=Active",
        "/analytics": "/workspace?tab=insights",
        "/ai/assistant": "/workspace",
        "/ai/content?q=launch": "/workspace?tab=library&q=launch",
        "/settings": "/workspace?tab=brand",
        "/ai/generate": "/studio?tab=content",
    }
    for path, location in expected.items():
        response = client.get(path)
        assert response.status_code == 302
        assert response.headers["Location"] == location


def test_post_without_csrf_token_is_rejected(monkeypatch):
    monkeypatch.setattr("app.query", lambda *args, **kwargs: None)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
    response = app.test_client().post("/auth/login", data={"email": "x", "password": "y"})
    assert response.status_code == 400


def test_provider_without_key_uses_explicit_demo_response(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    text, model = ai_service.generate_text(
        "gpt",
        "Create one Social Post in a friendly tone for Demo Business, "
        "a local business serving its community. Brand voice: warm. "
        "Campaign: Neighbourhood introduction. Campaign goal: Introduce a new offer. "
        "Make the result specific but do not invent facts.\n\nBrief: launch a new print",
    )
    assert model == "GPT (demo)"
    assert "Demo draft" in text
    assert "Demo Business" in text
    assert "launch a new print" in text


@pytest.mark.parametrize(
    ("industry", "market", "brief"),
    [
        ("Agriculture", "Uttarakhand, India", "introduce seasonal apples from local farms"),
        ("Medical services", "London, UK", "explain how to book a first clinic visit"),
    ],
)
def test_demo_content_drafts_follow_any_industry_brief(industry, market, brief):
    prompt = (
        "Create one Social Post in a friendly tone for Field & Form, "
        f"a company in {industry}. Brand voice: clear. Target audience: local customers. "
        f"Primary market: {market}. Campaign: New season. Campaign goal: Share useful information. "
        f"Make the result specific but do not invent facts.\n\nBrief: {brief}"
    )

    text = ai_service._mock(prompt, "gpt")

    assert brief in text
    assert "thoughtful print" not in text
    assert "verify product facts" in text


@pytest.mark.parametrize(
    ("question", "expected_focus"),
    [
        ("What are market ideas for a clinic appointment service?", "clinic appointment service"),
        ("Give me ideas for a towel and toothbrush.", "towel and toothbrush"),
    ],
)
def test_assistant_demo_brainstorms_any_product_and_avoids_regulated_claims(question, expected_focus):
    response = ai_service._mock(
        "You are a practical marketing assistant for Field & Form (Medical services). "
        f"User question: {question}",
        "gpt",
    )

    assert expected_focus in response
    assert "market" in response.lower()
    assert "treatment" in response
    assert "substantiated claims" in response


def test_content_prompt_supports_global_products_and_regulated_industries(monkeypatch):
    active_user = {
        "id": 3, "company_id": 2, "name": "Demo User", "email": "demo@example.test",
        "role": "company_user", "is_active": 1, "company_name": "Field & Form", "industry": "Agriculture",
    }
    company = {
        "name": "Field & Form", "industry": "Agriculture", "brand_voice": "clear",
        "target_audience": "local growers", "market_area": "Uttarakhand, India",
        "business_notes": "Small farm produce boxes.", "brand_palette": "#74866C, #E8DAC2",
        "visual_notes": "Natural light and clean, factual product imagery.",
    }
    monkeypatch.setattr("app.query", lambda sql, *args, **kwargs: [] if "assistant_messages" in sql else active_user)
    monkeypatch.setattr(
        "blueprints.studio.query",
        lambda sql, *args, **kwargs: company if "SELECT name,industry" in sql else [],
    )
    monkeypatch.setattr("blueprints.studio.execute", lambda *args, **kwargs: 9)
    monkeypatch.setattr("blueprints.studio.log_activity", lambda *args, **kwargs: None)
    captured = {}

    def generate_text(provider, prompt):
        captured["prompt"] = prompt
        return "Draft idea", "GPT (demo)"

    monkeypatch.setattr("blueprints.studio.generate_text", generate_text)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = active_user["id"]
        session["csrf_token"] = "test-csrf"

    response = client.post(
        "/studio?tab=content",
        data={
            "csrf_token": "test-csrf",
            "task": "generate",
            "content_type": "Social Post",
            "tone": "Friendly",
            "provider": "gpt",
            "brief": "Market ideas for a clinic and a farm produce box",
        },
    )

    assert response.status_code == 200
    assert "any product, service, or industry, in any country" in captured["prompt"]
    assert "health or medical topics" in captured["prompt"]
    assert "For agriculture" in captured["prompt"]
    assert "Small farm produce boxes." in captured["prompt"]
    assert "#74866C, #E8DAC2" in captured["prompt"]


def test_brand_profile_saves_business_and_visual_notes(monkeypatch):
    active_user = {
        "id": 3, "company_id": 2, "name": "Demo User", "email": "demo@example.test",
        "role": "company_user", "is_active": 1, "company_name": "Field & Form", "industry": "Retail",
    }
    monkeypatch.setattr("app.query", lambda *args, **kwargs: active_user)
    captured = {}
    monkeypatch.setattr("blueprints.main.execute", lambda sql, params: captured.update(sql=sql, params=params))
    monkeypatch.setattr("blueprints.main.log_activity", lambda *args, **kwargs: None)
    app = create_app({"TESTING": True, "SECRET_KEY": "test-key"})
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = active_user["id"]
        session["csrf_token"] = "test-csrf"

    response = client.post(
        "/settings",
        data={
            "csrf_token": "test-csrf",
            "name": "Field & Form",
            "industry": "Retail",
            "market_area": "India",
            "business_notes": "We make small-batch home goods.",
            "brand_palette": "#74866C, #E8DAC2",
            "visual_notes": "Soft natural light and handmade textures.",
        },
    )

    assert response.status_code == 302
    assert "business_notes=%s" in captured["sql"]
    assert captured["params"][-4:-1] == (
        "We make small-batch home goods.",
        "#74866C, #E8DAC2",
        "Soft natural light and handmade textures.",
    )


def test_assistant_demo_provides_actionable_schedule():
    response = ai_service._mock(
        "You are a practical marketing assistant for Demo Business (Retail). "
        "User question: Can you suggest a posting schedule for the week?",
        "gpt",
    )
    assert "Monday" in response
    assert "Wednesday" in response
    assert "Friday" in response


@pytest.mark.parametrize(
    ("question", "industry", "expected_phrases"),
    [
        ("Give me marketing ideas for a cafe.", "Cafe", ("food-and-drink collaboration", "Premium weekend table")),
        ("How can we market school water bottles?", "Retail", ("Personalisation bar", "School-ready collection")),
        ("How can we market our tuition institute?", "Education", ("Open-class preview", "verified course and fee information")),
    ],
)
def test_assistant_demo_gives_specific_cafe_and_bottle_ideas(question, industry, expected_phrases):
    response = ai_service._mock(
        f"You are a practical marketing assistant for a local business ({industry}). "
        f"User question: {question}",
        "gpt",
    )

    for phrase in expected_phrases:
        assert phrase in response


def test_invalid_provider_is_rejected():
    try:
        ai_service.generate_text("other", "brief")
    except ValueError as exc:
        assert "GPT, Gemini, Claude, or Perplexity" in str(exc)
    else:
        raise AssertionError("Invalid provider should fail explicitly.")


@pytest.mark.parametrize(
    ("provider", "key", "body", "url_part", "expected"),
    [
        ("gpt", "OPENAI_API_KEY",
         {"choices": [{"message": {"content": "OpenAI draft"}}]},
         "/v1/chat/completions", "OpenAI draft"),
        ("gemini", "GEMINI_API_KEY",
         {"candidates": [{"content": {"parts": [{"text": "Gemini draft"}]}}]},
         ":generateContent", "Gemini draft"),
        ("claude", "ANTHROPIC_API_KEY",
         {"content": [{"type": "text", "text": "Claude draft"}]},
         "/v1/messages", "Claude draft"),
        ("perplexity", "PERPLEXITY_API_KEY",
         {"choices": [{"message": {"content": "Perplexity draft"}}]},
         "/chat/completions", "Perplexity draft"),
    ],
)
def test_provider_adapters_send_requests_and_extract_text(monkeypatch, provider, key, body, url_part, expected):
    monkeypatch.setenv(key, "test-key")
    captured = {}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return body

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        return Response()

    monkeypatch.setattr(ai_service.requests, "post", fake_post)
    text, model = ai_service.generate_text(provider, "A short marketing brief")

    assert text == expected
    assert url_part in captured["url"]
    assert captured["kwargs"]["timeout"] == 45
    assert captured["kwargs"]["json"]
    assert model
