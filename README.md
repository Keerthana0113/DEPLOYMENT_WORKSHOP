# GitTriage AI-Automated PR & Issue Triage Engine

Welcome! This is a **2-hour hands-on workshop** for the session
**“Build with Google AI: From Gemini API to Event-Driven Applications.”**

You will build a  Python service that:

1. Reads messy GitHub issues / PR descriptions / incident notes  
2. Classifies them with the **Gemini API** into strict JSON (Pydantic)  
3. Saves tickets to **Firestore** (or a local JSON fallback)  
4. Triggers an **event-driven escalation** for P0 / critical tickets  

No enterprise boilerplate — just a flat layout you can finish in one lab.

---

## Architecture (end-to-end)

```
  UI / Swagger                        GitTriage AI
 ┌──────────────────┐               ┌──────────────────────────────────┐
 │  POST /triage    │──────────────▶│  FastAPI (03_app.py)             │
 │  sample JSON     │               │    │                             │
 └──────────────────┘               │    ▼                             │
                                    │  GitTriager                      │
                                    │  (gemini_service.py)             │
                                    │    │  SHA-256 cache.json         │
                                    │    │  google-genai SDK           │
                                    │    ▼                             │
                                    │  TriageResult (Pydantic)         │
                                    │    │                             │
                                    │    ├─▶ TicketStorage             │
                                    │    │   Firestore ──or──          │
                                    │    │   local_tickets.json        │
                                    │    │                             │
                                    │    └─▶ process_triage_event()    │
                                    │        P0 banner + optional      │
                                    │        ALERT_WEBHOOK_URL POST    │
                                    └──────────────────────────────────┘
```

---

## setup

```bash
# 1) Clone (or unzip) the workshop repo
git clone <your-repo-url> gittriage-ai
cd gittriage-ai

# 2) Create + activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3) Install dependencies
pip install -r requirements.txt

# 4) Configure your Gemini API key
cp .env.example .env
# Edit .env and paste a key from https://aistudio.google.com/
# GEMINI_API_KEY=AIza...
# Optional: change GEMINI_MODEL if you hit free-tier rate limits

# 5) Smoke-check tests (no Gemini quota used)
pytest -q
```

Python 3.10+ required. Run all commands from the project root.

---

## Modules

| Module | Edit | Run |
|--------|------|-----|
| 1 — Gemini basics | `01_gemini_basics.py` | `python 01_gemini_basics.py` |
| 2 — Structured JSON | `02_structured_triage.py` | `python 02_structured_triage.py` |
| 3 — API + events | `03_app.py` | `python 03_app.py` → http://127.0.0.1:8000/ |

Each module file has `# TODO` blocks with hints. Complete them first — use `solutions/` only if you are stuck.

### Live demo / catch-up solutions

```bash
python solutions/01_gemini_basics_solution.py
python solutions/02_structured_triage_solution.py
python solutions/03_app_solution.py
```

Module 3 UI: http://127.0.0.1:8000/ · API docs: http://127.0.0.1:8000/docs

---

## Project layout

```
gittriage-ai/
├── 01_gemini_basics.py
├── 02_structured_triage.py
├── 03_app.py
├── static/index.html          # Module 3 UI
├── core/                      # config, schemas, Gemini, storage, events
├── solutions/                 # completed modules
├── tests/
├── sample_payloads.json
├── requirements.txt
├── .env.example
└── README.md
```

Runtime files (gitignored, created while you test):

- `cache.json` — cached Gemini answers (same text → no re-call)
- `local_tickets.json` — saved tickets when Firebase is not configured

---

##  Firebase setup

1. Create a Firebase project at [https://console.firebase.google.com/](https://console.firebase.google.com/)  
2. Enable **Cloud Firestore** (start in test mode for the lab)  
3. Project settings → **Service accounts** → Generate new private key  
4. Save the JSON file as `firebase-credentials.json` in the project root  
5. Confirm `.env` has `FIREBASE_CREDENTIALS_PATH=firebase-credentials.json`   
4. Restart the app — responses show `"storage_backend": "firestore"`

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `Missing GEMINI_API_KEY` | Copy `.env.example` → `.env` and paste a real key |
| HTTP 429 | Wait ~30s, or reuse the same text (cache hit) |
| `ImportError: core` | Run from the project root |
| Port 8000 in use | Stop the other process or change the port in `uvicorn.run` |
