# Marc AI

Marc AI (“Marketing AI”) is a focused marketing workspace for small teams, independent businesses, and institutions. Free-text company profiles and briefs support products and services in any city, district, state, or country—not a fixed set of industries or locations.

## Project structure

```text
.
├── .gitignore
├── README.md
├── app.py
├── config.py
├── db.py
├── utils.py
├── seed.py
├── schema.sql
├── requirements.txt
├── .env.example
├── blueprints/
│   ├── __init__.py
│   ├── auth.py
│   ├── main.py
│   ├── workspace.py
│   ├── studio.py
│   ├── dashboard.py
│   ├── campaigns.py
│   ├── ai_tools.py
│   ├── analytics.py
│   └── admin.py
├── services/
│   └── ai_service.py
├── migrations/
│   ├── 001_add_company_market_area.sql
│   └── 002_add_brand_notes.sql
├── database/
│   └── schema.sql
├── templates/
│   └── markai/
│       ├── base.html
│       ├── landing.html
│       ├── workspace.html
│       ├── studio.html
│       ├── workspace_*.html
│       ├── dashboard.html
│       ├── campaigns.html
│       ├── campaign_form.html
│       ├── generate.html
│       ├── content.html
│       ├── assistant.html
│       ├── analytics.html
│       ├── settings.html
│       └── admin.html
├── static/
│   ├── css/markai.css
│   ├── css/markai-polish.css
│   ├── css/markai-flow.css
│   ├── images/
│   └── js/
│       ├── markai.js
│       ├── markai-flow.js
│       ├── creative-export.js
│       └── vendor/chart.umd.min.js
└── tests/
    └── test_markai.py
```

## Setup

Requirements: Python 3.10+ and a running MySQL server.

1. Create and activate a virtual environment, then install packages:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create the database tables:

   ```bash
   mysql -u root -p < schema.sql
   ```

   For an existing Marc AI database, apply both migrations once:

   ```bash
   mysql -u root -p marc_ai < migrations/001_add_company_market_area.sql
   mysql -u root -p marc_ai < migrations/002_add_brand_notes.sql
   ```

3. Configure local settings and credentials:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` with MySQL credentials and a long random `SECRET_KEY`. Add any provider keys you have. Leave AI keys blank to use demo responses. The demo credentials in the example are for local evaluation only; change them before sharing or deploying.

4. Insert the sample administrator, company, user, campaigns, content, and analytics:

   ```bash
   python seed.py
   ```

   Defaults for a fresh local database:

   - Admin: `admin@marcai.local` / `ChangeMe123!`
   - Demo company user: `demo@marcai.local` / `DemoPass123!` (Demo Business, a generic multi-industry example)

   Override these with `SEED_ADMIN_*` and `SEED_DEMO_*` variables in `.env` before seeding. The script does not reset passwords for existing accounts.

5. Start the app:

   ```bash
   flask --app app run --debug
   ```

   Visit 
   < https://marc-ai-7uop.onrender.com >
   Choose **Explore demo** to enter the seeded workspace without signing in.

## GPT, Gemini, Claude, and Perplexity

The provider wrapper sends requests server-side; API keys are never sent to the browser. Configure one or more keys in `.env`:

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-3-5-haiku-latest
PERPLEXITY_API_KEY=
PERPLEXITY_MODEL=sonar
```

Model names can be changed to models available to your provider account. With no key, the selected provider returns a visibly labeled demo draft so the app remains usable. A configured provider's request errors are surfaced in the interface rather than silently replaced with mock text.

The demo seed includes a sample Mybot conversation, activity, campaigns, KPIs, and an editable example post. Demo campaign budgets are notes in Indian rupees only. The sample brand can target customers across India, including Delhi NCR, Uttarakhand, Mumbai, Bengaluru, Pune, Uttar Pradesh, Jaipur, and Agra; each company can set its own service area in Brand settings. Local Jaipur, Agra, and home-interior photos keep the visual demo independent of third-party image servers. Photo sources: [Jaipur Amber Fort](https://images.unsplash.com/photo-1599661046827-dacff0c0f09a), [Taj Mahal](https://images.unsplash.com/photo-1548013146-72479768bada), and [home interior](https://images.unsplash.com/photo-1600210492493-0946911123ea). Chart.js is bundled locally with its MIT license alongside the library.

Brand settings can save factual business notes and visual direction (palette, style, image mood, and backgrounds); content generation and Mybot reuse those notes as context. Creative Studio currently exports JPG slides and a PDF from browser-rendered designs. Canva, social account connections, editable DOCX/PPTX exports, and rendered MP4/MP3 are not yet integrated; those need their official APIs or a selected media provider and credentials.

Perplexity uses its Sonar chat-completions API when `PERPLEXITY_API_KEY` is configured. “Antigravity” is not wired as an LLM because an API provider/model endpoint was not specified. Draft formats include social/static posts, carousels, stories, collages, flyers, greetings, brochures, presentation outlines, emails, and reel/video scripts. The browser can export visual drafts as JPG slides or a PDF using standard or custom canvas ratios, optionally with a user-selected product photo and saved hex palette. DOCX/PPTX files, Canva editing, connected social accounts, and rendered MP4/MP3 are not implemented; they need their official integrations, developer credentials, and a selected media provider.

## Product flow

Marc AI keeps the main experience to three screens: the public landing page, a tabbed workspace, and a campaign/content studio. About and sign-in open as dialogs; Mybot stays available as a floating chat helper throughout company pages, with history stored per user. The demo CTA enters directly without an account. The demo mode is enabled by default for local evaluation and signs into the seeded demo user. Set `DEMO_MODE=false` before deploying publicly.

## Included workflows

- Public landing and compact in-portal About page
- Company signup, login/logout, hashed passwords, and role-based company/admin pages
- Campaign create, edit, archive, delete, filter, search, timeline, and CSV export
- Content generation with GPT, Gemini, Claude, or Perplexity; drafts are saved to the content library
- JPG carousel/post exports and print-to-PDF; reel planning includes audio mood suggestions and publishing checks
- Company brand voice and audience reused in generator and assistant prompts
- Persistent Mybot chat history
- Campaign status/channel charts and manually entered impressions, clicks, conversions, and CTR
- Admin overview, user access toggle, company/campaign/content totals, and recent activity

MySQL is the application database. The workspace stays focused on marketing planning and content.

## Deploy on Render

The repository includes a Render Blueprint in `render.yaml`. In the Render Dashboard, choose **New → Blueprint**, connect `Anshita6021/Marc-AI` on the `main` branch, and apply the Blueprint. It configures a Singapore web service using Gunicorn, secure session cookies, a generated secret key, and demo mode disabled. New pushes to `main` deploy automatically.

This Blueprint intentionally does not create a database. Marc AI requires MySQL; Render's managed relational database documentation covers PostgreSQL, which this project does not use. Provision a separate reachable MySQL database, then set the Blueprint's `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` values in Render. Do not put database credentials in GitHub or this file.

Before using the app:

1. Apply `schema.sql` to the MySQL database.
2. In the Render service Shell, run `python seed.py` once to create the administrator and generic demo data. The Blueprint generates non-default seed passwords; retrieve them from the service's environment settings and change them after first use.
3. Add any AI provider keys in Render's environment settings. Blank provider keys use the clearly labeled demo responses.

The landing page is public without a database connection. Sign-up, login, and workspace features require the MySQL database to be configured and seeded. `DEMO_MODE=false` prevents all visitors from sharing one writable demo account.

## Tests

```bash
pytest -q
```

The Flask development server is intended for local use. For deployment, use HTTPS, set a private random secret, secure the session cookie, protect database credentials, and use an appropriate production WSGI server.
