import os
import re

import requests


PROVIDERS = {
    "gpt": {
        "key": "OPENAI_API_KEY",
        "model": "OPENAI_MODEL",
        "default": "gpt-4o-mini",
    },
    "gemini": {
        "key": "GEMINI_API_KEY",
        "model": "GEMINI_MODEL",
        "default": "gemini-2.0-flash",
    },
    "claude": {
        "key": "ANTHROPIC_API_KEY",
        "model": "ANTHROPIC_MODEL",
        "default": "claude-3-5-haiku-latest",
    },
    "perplexity": {
        "key": "PERPLEXITY_API_KEY",
        "model": "PERPLEXITY_MODEL",
        "default": "sonar",
    },
}
PROVIDER_LABELS = {
    "gpt": "GPT",
    "gemini": "Gemini",
    "claude": "Claude",
    "perplexity": "Perplexity",
}


def available_providers():
    return {name: bool(os.getenv(config["key"])) for name, config in PROVIDERS.items()}


def _mock(prompt, model):
    question = prompt.partition("User question:")[2].strip()
    if question:
        company = re.search(r"assistant for (.*?) \(", prompt)
        name = company.group(1) if company else "your brand"
        question = " ".join(question.split())[:600]
        if any(word in question.lower() for word in ("schedule", "calendar", "week", "posting")):
            return (
                f"Here’s a light one-week rhythm for {name}:\n\n"
                "• Monday — Answer one real customer question or share a useful tip.\n"
                "• Wednesday — Show a product, service, process, or real behind-the-scenes detail.\n"
                "• Friday — Invite people to explore, reply, book, visit, or save the post.\n\n"
                "Adapt the examples to your audience and market. Use replies and clicks "
                "as signals for what to test next; this is a starting point, not a performance guarantee."
            )
        focus_match = re.search(
            r"\b(?:for|about|promote|promoting|launch|launching|sell|selling)\s+"
            r"(?:(?:a|an|the|my|our)\s+)?([^?.!]+)",
            question,
            re.IGNORECASE,
        )
        focus = " ".join(focus_match.group(1).split()).strip(" ,") if focus_match else "your product or service"
        industry_match = re.search(r"assistant for .*? \((.*?)\)", prompt)
        industry = industry_match.group(1).lower() if industry_match else ""
        if any(word in f"{question} {industry}".lower() for word in ("cafe", "café", "restaurant", "coffee shop", "bakery")):
            return (
                f"Creative market ideas for {focus}:\n\n"
                "• Local food-and-drink collaboration: build a limited weekend pairing with a nearby bakery, roaster, "
                "dessert maker, or beverage brand. Agree on the offer and credit both partners.\n"
                "• Creator tasting: invite a few local food creators for an honest preview; disclose the partnership "
                "and use a trackable reservation link or code.\n"
                "• Premium weekend table: offer a book-ahead, limited-seat tasting or themed supper with thoughtful "
                "service and a clear menu, price, and cancellation policy.\n"
                "• Make it participatory: host a small tasting, pairing, or recipe workshop and share attendee-created "
                "content only with permission.\n\n"
                "Test one idea at a time; compare confirmed bookings and repeat visits, not just likes. "
                "Treat demand as a hypothesis and adjust to your actual capacity and audience."
            )
        if any(word in f"{question} {focus}".lower() for word in ("bottle", "flask", "tumbler", "water jug")):
            return (
                f"Creative market ideas for {focus}:\n\n"
                "• Bedazzled bottle drop: offer a made-to-order decorative design for the outside of the bottle; "
                "keep the mouth and drink-contact surfaces clear and use durable, cleanable materials suited to its care instructions.\n"
                "• Personalisation bar: let customers choose names, colors, or securely attached outer charms for their bottle.\n"
                "• New Year or gifting workshop: run a bookable bottle-decorating session and offer a matching "
                "gift hamper or take-home kit.\n"
                "• School-ready collection: offer durable name and color choices for school bottles; for children, "
                "use age-appropriate, securely attached decorations and avoid small detachable parts.\n"
                "• Creator collaboration: partner with a local artist or parent-focused creator to show the design "
                "process and real customization options, with sponsorship disclosed.\n\n"
                "Show only materials and features you can verify. Test workshop bookings and personalized orders "
                "before making a larger batch."
            )
        if any(word in f"{question} {focus} {industry}".lower() for word in ("school", "college", "tuition", "institute", "coaching", "academy", "university")):
            return (
                f"Creative marketing ideas for {focus}:\n\n"
                "• Open-class preview: run a short sample lesson or campus tour so families can experience the teaching or facilities.\n"
                "• Parent and student Q&A: host a small session about course choices, schedules, fees, and how to get support.\n"
                "• Local educator partnerships: invite relevant teachers or student-community creators to share a disclosed, honest visit or interview.\n"
                "• Useful study series: publish a weekly subject tip, application checklist, or student project spotlight using approved examples.\n\n"
                "Use verified course and fee information. Don't promise exam scores, admissions, jobs, or other outcomes; "
                "check student permissions before sharing names, images, or work."
            )
        return (
            f"Market ideas for {focus}:\n\n"
            f"• Collaboration: pair {focus} with a complementary local business, maker, or service for a clearly scoped offer.\n"
            f"• Influencer marketing: invite a few relevant creators to try or demonstrate {focus}; disclose paid or gifted partnerships.\n"
            "• Experience: create a small, bookable workshop, launch, or premium weekend event with clear capacity and terms.\n"
            "• Personalisation: test a seasonal bundle, customization option, or customer-created story that fits the product.\n"
            "• Measure one useful outcome—enquiries, bookings, visits, or sales—before scaling.\n\n"
            "These are starting hypotheses, not validated market research. For health or medical topics, avoid "
            "diagnosis, treatment, and outcome promises; for agriculture, don't promise yields or product results. "
            "Use only substantiated claims and check applicable local rules."
        )

    details = re.search(r"Create one (.*?) in a (.*?) tone for ([^,]+),", prompt)
    content_type = details.group(1) if details else "social post"
    tone = details.group(2) if details else "friendly"
    company = details.group(3) if details else "your brand"
    audience_match = re.search(r"Target audience: (.*?)\. Primary market:", prompt)
    audience = audience_match.group(1) if audience_match else "your audience"
    market_match = re.search(r"Primary market: (.*?)\. Campaign:", prompt)
    market = market_match.group(1) if market_match else "your market"
    campaign_match = re.search(r"Campaign: (.*?)\. Campaign goal:", prompt)
    campaign = campaign_match.group(1) if campaign_match else "your next campaign"
    goal_match = re.search(r"Campaign goal: (.*?)\. ", prompt)
    goal = goal_match.group(1) if goal_match else campaign
    brief = prompt.partition("Brief:")[2].strip()
    idea = (brief or goal or "introduce one useful product or service").strip().rstrip(" .")[:240]
    opener = "A useful idea for everyday life."
    if "bold" in tone:
        opener = "A better everyday starts here."
    elif "witty" in tone:
        opener = "Small upgrade, big everyday energy."
    elif "professional" in tone:
        opener = "A thoughtful choice, made for real needs."
    context = f"{company} · for {audience} in {market}"

    drafts = {
        "social post": (
            f"{opener}\n\n{idea}.\n\nShow one real product, service, or process detail "
            f"that matters to {audience}. Invite people to learn more, visit, or get in touch.\n\n{context}"
        ),
        "static post": (
            f"Headline: {opener}\n\n{idea}.\n\n"
            f"Show one verified detail for {audience}, then invite them to learn more.\n\n{context}"
        ),
        "carousel post": (
            f"Slide 1: {opener}\n\nSlide 2: {idea}.\n\n"
            "Slide 3: Show a verified feature, ingredient, material, or service detail.\n\n"
            "Slide 4: Explain a real use, benefit, or experience without unsupported claims.\n\n"
            "Slide 5: Invite people to ask a question or take the next relevant step."
        ),
        "story": (
            f"Frame 1: {opener}\n\nFrame 2: {idea}.\n\n"
            "Frame 3: Show one verified detail and invite people to learn more."
        ),
        "collage": (
            f"Visual idea: arrange real product or service details around “{opener}” in a balanced collage.\n\n"
            f"Headline: {idea}.\n\nCaption: Show only details that are true for {company}; invite a question."
        ),
        "flyer": (
            f"Headline: {opener}\n\n{idea}.\n\n"
            "Details: Add only confirmed dates, prices, locations, and terms.\n"
            "Call to action: Learn more or get in touch."
        ),
        "image post": (
            f"Overlay headline: {opener}\n\nSupporting line: {idea}.\n\n"
            "Caption: Share one verified detail, then invite your audience to learn more."
        ),
        "ad copy": (
            f"{opener}\n\n{idea}.\n\nDiscover what {company} offers and see whether it fits your needs. "
            "Learn more or get in touch."
        ),
        "email": (
            f"Subject: A useful idea from {company}\n\n"
            f"Hello,\n\n{opener} {idea}.\n\n"
            "Explore the details and reply with any questions.\n\nWarmly,\nThe team"
        ),
        "blog outline": (
            f"Working title: A closer look at {idea}\n\n"
            "1. Introduce the audience question or need.\n"
            "2. Explain the product, service, or idea using verified details.\n"
            "3. Share practical considerations, use cases, or questions to ask.\n"
            "4. Close with a relevant next step and sources for any factual claims."
        ),
        "brochure": (
            f"Cover: {opener}\n\nOverview: {idea}.\n\n"
            "What to know: Share confirmed features, practical details, and who the offer is for.\n\n"
            "Next step: Add verified contact information and a clear invitation."
        ),
        "presentation outline": (
            f"Slide 1: {opener}\n\nSlide 2: The audience need or opportunity.\n\n"
            f"Slide 3: {idea}.\n\nSlide 4: Verified offer details.\n\n"
            "Slide 5: A small test and what to measure.\n\nSlide 6: Next steps."
        ),
        "greeting": (
            f"Hello!\n\n{opener} {idea}.\n\n"
            "Wishing you a lovely day. Add the recipient or occasion if you’d like to make this more personal."
        ),
        "reel script / shot list": (
            f"Hook: {opener}\n\nShot 1: Show a real product, service, person, or place.\n"
            f"Shot 2: Bring in the idea: {idea}.\n"
            "Shot 3: Share one verified detail and a simple call to action.\n\n"
            "Caption: What would you like to know? Share a question below.\n"
            "Sound direction: choose a sound that suits your audience; check usage rights before publishing."
        ),
        "video script / caption": (
            f"Opening shot: show a real product, service, person, or place relevant to {idea}.\n"
            f"On-screen text: {opener}\n"
            "Show one verified detail or a real step in the experience.\n"
            "Caption: What would you like to know? Share a question below.\n"
            "Sound direction: choose a sound that suits your audience; check usage rights before publishing."
        ),
    }
    draft = drafts.get(content_type, drafts["social post"])
    return (
        f"{draft}\n\nKeywords: {idea}, {audience}, useful ideas\n"
        "Hashtags: #SmallBusiness #LocalBusiness #MadeForYou #DiscoverMore #MarketingIdeas\n\n"
        "Demo draft — verify product facts, regulated claims, and music usage rights before publishing."
    )


def generate_text(provider, prompt):
    if provider not in PROVIDERS:
        raise ValueError("Select GPT, Gemini, Claude, or Perplexity.")
    display_name = PROVIDER_LABELS[provider]
    config = PROVIDERS[provider]
    api_key = os.getenv(config["key"])
    if not api_key:
        return _mock(prompt, provider), f"{display_name} (demo)"

    model = os.getenv(config["model"], config["default"])
    try:
        if provider == "gpt":
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7},
                timeout=45,
            )
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"]
        elif provider == "gemini":
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                params={"key": api_key},
                json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.7}},
                timeout=45,
            )
            response.raise_for_status()
            text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        elif provider == "perplexity":
            response = requests.post(
                "https://api.perplexity.ai/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7},
                timeout=45,
            )
            response.raise_for_status()
            text = response.json()["choices"][0]["message"]["content"]
        else:
            response = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
                json={"model": model, "max_tokens": 1200, "messages": [{"role": "user", "content": prompt}]},
                timeout=45,
            )
            response.raise_for_status()
            text = "\n".join(part["text"] for part in response.json()["content"] if part["type"] == "text")
    except (requests.RequestException, KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"{display_name} could not generate a response. Check the API key, model, and provider status.") from exc
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError(f"{display_name} returned an empty response.")
    return text.strip(), model
