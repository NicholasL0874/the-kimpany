# AGENTS.md — Pre-Arrival Brief (Offline MDT Prototype)

## Project Overview

Build a local web application prototype (**Pre-Arrival Brief // MDT**) for law enforcement situational awareness. The app simulates an in-car Mobile Data Terminal (MDT) that queries a fictionalized SQLite police database, surfaces deterministic officer-safety alerts, translates raw CAD shorthand/dispatch codes using a local reference table, generates strictly cited pre-arrival summaries via a local Ollama model (`qwen3.5:4b`), and delivers a 10–15 second spoken radio-cadence brief.

---

## Repository Context & Reference Assets

Before writing code, inspect the repository root for these existing resources:

* **`henderson_pd_dispatch_codes.csv`**: Contains Henderson PD incident/dispatch codes and their plain-English meanings.
  * **Dual Purpose:**
    1. **Synthetic Data Generation:** Use these codes to generate realistic, fictionalized CAD caller notes that mimic dispatchers typing rapid short-form abbreviations (e.g., `PR`, `SUBJ`, `415-D`, `GOA`, `UTL`, `POSS`) into the system.
    2. **AI Grounding / Translation:** Load this CSV into the backend (or inject relevant code definitions into the Ollama system prompt / lookup layer) so the local LLM accurately decodes shorthand dispatch logs into clear, natural radio-cadence English without guessing.
* **`References/`**: A directory in the repository root containing PDFs and miscellaneous reference documents. Consult these files whenever you need additional domain context, formatting details, or background specifications for building the application.

---

## Setup, Run & Verification Commands

Run from the repository root:

* **Create virtual environment & install dependencies:**

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
* **Pull & verify local Ollama model:**

  ```bash
  ollama pull qwen3.5:4b
  curl -s http://127.0.0.1:11434/api/tags
  ```
* **Start the local FastAPI backend (auto-seeds `mock_police.db` on startup):**

  ```bash
  uvicorn local_ollama_backend:app --host 127.0.0.1 --port 8000 --reload
  ```
* **Launch the frontend:** Open `http://127.0.0.1:8000/drive` in Chrome/Edge for driving or `http://127.0.0.1:8000/` for parked details. A direct HTML file open also supports the scripted demo.

---

## Non-Negotiable Constraints

1. **Offline core / optional services:** SQLite, Ollama, the HTML UI, typed questions, and browser-local speech must work offline. ElevenLabs speech and Mapbox maps are optional. Keep UI assets local and use no external JS/CSS. Load credentials from the ignored root `.env` or process environment. Keep the ElevenLabs key on the backend. The browser may receive only a Mapbox public token. Never include credentials in tracked files or logs. See [LIVE_DEMO.md](LIVE_DEMO.md) for setup and offline rehearsal.
2. **Zero Real CJI:** Use only fictionalized synthetic Henderson, NV records generated using `henderson_pd_dispatch_codes.csv`. Never include real personal data.
3. **Deterministic Safety First:** Never let the LLM invent or decide `premise_hazards` or officer-safety alerts. Query them directly from SQLite and return them untouched in `alerts`.
4. **Strict Citation Grounding:** Every AI summary bullet MUST include a `citation` (exact record ID, e.g., `HPD-26-51488`) and a `quote` (exact verbatim substring copied from that raw CAD/RMS record).
5. **Unit-Level Isolation:** `master_locations` must store `street_number`, `street_name`, and `unit_number` separately so calls to units such as B204 and A204 stay isolated.

---

## Specification 1: Backend (`local_ollama_backend.py`)

* **Framework:** FastAPI bound to loopback. Same-origin localhost is used for dispatch writes and optional online features. CORS supports reads from the standalone HTML file.
* **Dispatch Code Loader:**
  * Read `henderson_pd_dispatch_codes.csv` at server startup into an in-memory dictionary/lookup table.
  * When building the prompt for Ollama, match any incident codes present in the retrieved CAD/RMS records against the CSV and include a compact **Code Glossary** block in the prompt so `qwen3.5:4b` translates every code accurately without bloating `num_ctx`.
* **Database (`mock_police.db`):** Auto-initialized on FastAPI `startup` if missing, with `PRAGMA foreign_keys = ON;` and 3 tables:
  * `master_locations (location_id, street_number, street_name, unit_number, longitude, latitude)`. Coordinates are optional and only seeded for a public demo site.
  * `premise_hazards (hazard_id, location_id, severity, label, source_id)` — `severity` is `'critical'` or `'hazard'`; `source_id` is the record the alert comes from, so the screen can show its date
  * `source_records (record_id, location_id, record_type, title, timestamp, body_text)` — `record_type` is `'RMS'` or `'CAD'`
  * Every earlier call and report at the same unit counts as history for a new call. Store times in UTC, and show Henderson time on screen and to the model.
  * `demo_scenarios.py` defines 25 fictional calls, including two buildings with 40 archived calls each. Only 3 belong to Unit 307 at Juniper Lantern and only 2 belong to B204 at Slate Finch. Archived calls supply evidence without appearing in the active picker.
  * Run `python demo_scenarios.py` after editing showcase fixtures to refresh the generated data embedded in the standalone HTML. `python demo_scenarios.py --check` verifies that it is current.
  * **Synthetic CAD Notes Style:** `CAD` entries should look like authentic rapid-fire dispatcher logs using codes from `henderson_pd_dispatch_codes.csv` and standard shorthand (`RP`, `ADV`, `SUBJ`, `POSS`, `LKA`, `GOA`).
* **Ollama Configuration (`http://127.0.0.1:11434/api/generate`):**
  * Default model: `qwen3.5:4b`
  * Enforce fast, non-rambling responses in the JSON payload:

    ```json
    {
      "model": "qwen3.5:4b",
      "prompt": "...",
      "format": "json",
      "stream": false,
      "think": false,
      "keep_alive": -1,
      "options": {
        "num_ctx": 4096,
        "num_predict": 300,
        "temperature": 0.1
      }
    }
    ```
* **API Endpoints:**
  * `POST /api/brief`: Accepts `{ street_number, street_name, unit_number }`. Looks up `location_id`, fetches deterministic `alerts` and unit-isolated `sources`, injects matched code definitions from `henderson_pd_dispatch_codes.csv`, and asks Ollama for short statements about the current call and the past records, each with a record ID and an exact quote. The app checks every statement against its record, adds the month, the number of past records and the weapons status by code, and joins them into `spoken_brief` (max 45 words) and `bullets` (`[{ text, citation, quote }]`). It returns `{ latency_ms, alerts, spoken_brief, bullets, sources }`.
  * `weapons_now` is read from the current call's notes by code, never by the model. The app removes what the model says about missing or unknown weapons and adds this status instead.
  * If a brief fails its checks, retry once and tell the model what was wrong. If it fails again, or Ollama is off, build the brief from the notes without AI (`status: "from_notes"`).
  * Code adds any weapon or injury in the notes that the model left out. In `/api/ask`, code answers questions about weapons, injuries, counts and the newest note. For other questions the model only picks the sentence, and the answer is that sentence in plain words.
  * `POST /api/reports`: Adds a past report to an address.
  * `POST /api/ask`: Accepts `{ street_number, street_name, unit_number, question }` with optional `previous_question` and `previous_answer` for interpreting spoken follow-ups. Asks Ollama (with the matched code glossary) for the sentence in that unit's `source_records` that best answers the question and returns `{ answer, source_case_number, verbatim_quote }`. The previous turn cannot serve as evidence.

---

## Specification 2: Frontend (`mdt_pre_arrival_brief.html`)

* **Design System:** High-contrast ruggedized patrol-car Dark Mode (`#090d13` obsidian background, `#121821` panels, crisp monospace metadata, red `#ef4444` critical chips, amber `#f59e0b` hazard chips, cyan/green Play button, bold red Stop/Mute button). The text should be easy to read.
* **Top Bar:**
  * Brand header (`PRE-ARRIVAL BRIEF // MDT`)
  * Scenario selector with fictional Henderson-area dispatches using codes from `henderson_pd_dispatch_codes.csv`. Show current caller observations, archived facts, and open questions separately. A diagnosis in a historical record does not establish what happened on the current call.
  * Status badge identifies offline operation or optional online services. The latency readout measures local generation.
  * View switch: **Driving view** at `/drive` and **Detail view** at `/`. Both use the same evidence and briefing state.
  * Mode toggle: **Live** (default, calls `/api/brief` and `/api/ask` on 127.0.0.1:8000) vs. **Backup (scripted)** (embedded JS scenarios, used automatically if localhost is unreachable).
* **Driving View:** The UI kit’s sign layout gives the address, dated alert, current facts, and playback controls priority. A new live call starts generation immediately. The officer controls playback with Space. Press it again to stop queued or active audio. Never start audio in response to dispatch activity alone.
* **Detail View, Zone 1 — Deterministic Alert Banner:** Renders `critical` (red) and `hazard` (amber) chips directly from database rules, labeled `DETERMINISTIC DATABASE ALERTS (NO AI)`.
* **Detail View, Zone 2 — 50/50 Split View:**
  * **Left Column (AI Brief & Voice):**
    * **Play Voice Brief** button using browser `window.speechSynthesis` or optional online speech. Voice speed defaults to `1.2×`, is saved locally, and is applied at the next playback.
    * **Stop** cancels active playback. The driving-view shortcut yields to native behavior in editable fields and focused controls.
    * Radio-cadence script box (plain English translated from CAD codes) + 3–4 grounded summary bullets with clickable blue citation pills (`[HPD-26-051488]`).
    * Quick Follow-Up Query box with clickable shortcut chips (`Gate code?`, `Prior weapons?`, etc.) and grounded cited answers. Local Ollama model should be queried with this if too
    complex.
  * **Right Column (Source Verification Drawer):**
    * Displays all raw `CAD` (short-form dispatcher notes) and `RMS` source cards for the active unit.
    * Clicking any citation pill on the left scrolls to the matching source card, highlights the card border in yellow, and wraps the exact verbatim `quote` in a `<mark>` highlight.

---

## Phased Build Instructions

Work **one phase at a time** and verify before proceeding:

1. **Phase 1 — Inspect Assets & Seed Database:** Inspect `henderson_pd_dispatch_codes.csv` and any relevant files in `References/`. Build the CSV loader and synthetic SQLite seed script in `local_ollama_backend.py` using realistic short-form dispatcher notes and unit-level isolation.
2. **Phase 2 — Grounded Ollama Backend:** Wire up `/api/brief` and `/api/ask` in `local_ollama_backend.py`, injecting matched dispatch code definitions into the prompt and using the fast `qwen3.5:4b` payload (`think: false`, `keep_alive: -1`). Test with `curl` to confirm shorthand CAD notes are accurately decoded into plain-English spoken briefs with verbatim citations.
3. **Phase 3 — Standalone MDT Frontend:** Build `mdt_pre_arrival_brief.html` with Demo/Live toggle, deterministic alert banner, raw CAD/RMS source verification drawer with verbatim highlighting, and Web Speech + Spacebar mute.
4. **Phase 4 — Offline Verification:** Verify Demo Mode works with Wi-Fi disabled, then verify Live Localhost Mode connects cleanly to `http://127.0.0.1:8000` with sub-5-second responses.
