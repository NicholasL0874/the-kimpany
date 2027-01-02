# AGENTS.md — Pre-Arrival Brief // MDT

This repository is an offline-first prototype for fictional Henderson-area dispatches. It retrieves exact-location CAD and RMS evidence from SQLite, shows deterministic safety alerts, and generates a short, cited pre-arrival brief with local Ollama. Aim for a calm 10–15 second read at the default voice speed. Use [LIVE_DEMO.md](LIVE_DEMO.md) for the presentation script and sample updates.

## Repository map

| Path | Purpose |
| --- | --- |
| `local_ollama_backend.py` | FastAPI app, SQLite initialization and queries, and Ollama briefing and question endpoints |
| `mdt_pre_arrival_brief.html` | Shared driving and parked UI, dispatcher console, and embedded scripted demo |
| `voice_routes.py`, `.env.example` | Optional ElevenLabs speech and Mapbox configuration |
| `demo_scenarios.py`, `demo_building.py` | Current fictional fixtures and the IDs used to retire old fixtures |
| `References/`, `Prototypes/` | Henderson dispatch code glossary and reference PDFs, plus earlier screen prototypes |
| `test_mdt.py`, `LIVE_DEMO.md` | Regression tests and the live rehearsal runbook |

## Run locally

Use Python 3.11 or later and Ollama. From the repository root on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path henderson_pd_dispatch_codes.csv)) {
    Copy-Item References/henderson_pd_dispatch_codes.csv .
}
ollama pull qwen3.5:4b
.\.venv\Scripts\python.exe -m uvicorn local_ollama_backend:app --host 127.0.0.1 --port 8000
```

On macOS or Linux, use `python3` and `.venv/bin/python`. The tracked glossary is in `References/`. The current loader expects a copy at the repository root. Start Ollama separately if needed and use `ollama list` or `http://127.0.0.1:11434/api/tags` to confirm the local model. If an Ollama build rejects structured JSON output, inspect its logs and check that the deterministic `from_notes` fallback still works.

- **Driving:** `http://127.0.0.1:8000/drive`
- **Parked details:** `http://127.0.0.1:8000/`
- **Dispatcher console:** `http://127.0.0.1:8000/?dispatch=1`
- **Standalone backup:** Open `mdt_pre_arrival_brief.html` directly for the embedded scripted scenarios. Use the hosted app for dispatch edits and microphone access.

Startup initializes `mock_police.db`. For testing or rehearsals, set `MDT_DB` to a separate SQLite path. Preserve user-added calls and reports when changing seeded data.

## Data, grounding, and safety

- Use fictional records and invented residential addresses. Keep real people, agency records, and criminal justice information out of fixtures, prompts, and optional provider requests. Use the Henderson glossary for realistic CAD shorthand and include only matched definitions in model prompts.
- Keep street number, street name, and unit separate. Normalize common street suffix and unit-label variants. Warn about near matches without merging their records. An unspecified unit cannot inherit unit-specific history or alerts. Archived calls at the exact unit remain available as history.
- Query premise alerts directly from SQLite. Keep their severity, label, source ID, and date. Derive current weapon status from dispatch notes. Preserve limits such as “Caller has not seen a weapon,” and distinguish caller reports, independent observations, and historical facts. A historical diagnosis cannot establish what happened today or whether the caller is credible.
- Every brief bullet needs a real record ID and a verbatim excerpt. A factual follow-up answer must point to supporting evidence. Label computed record counts as such. If the records do not establish an answer, say so. Keep prior conversation context out of the evidence set.
- Use short, attributed sentences. Prioritize verified critical alerts while preserving the 45-word brief budget. Keep alerts visible even if the spoken brief has no room for them. Let the officer do the investigating.

### Backend behavior

FastAPI binds to loopback. Keep dispatch writes and paid voice requests same-origin on localhost. The standalone file can use read-side endpoints. SQLite uses foreign keys and separate location, hazard, call, and source tables. Store source timestamps in UTC and display and prompt with Henderson local time. Add fields such as nullable `longitude` and `latitude` through idempotent migrations.

- `GET /api/calls` lists active calls. `POST /api/calls`, `POST /api/calls/{call_id}/updates`, and `POST /api/reports` add dispatch data and past reports locally.
- `POST /api/evidence` returns alerts, current notes, and exact-unit history without waiting for Ollama. `POST /api/brief` adds the spoken script, cited bullets, model status, and latency. Address requests use `street_number`, `street_name`, and `unit_number`; use `call_id` to select the exact dispatch when available.
- `POST /api/ask` accepts a question and optional `previous_question` and `previous_answer`. The previous turn helps resolve references only. Ollama selects supporting record text for questions that need it, and the backend checks citations and abstains when needed.

Ollama uses the loopback `/api/generate` endpoint with `qwen3.5:4b`, JSON output, no streaming or thinking, and `keep_alive: -1`. Current generation options are `num_ctx: 4096`, `num_predict: 300`, and `temperature: 0.1`. Send only the exact-unit evidence slice. Retry a rejected brief once and fall back to the notes when local inference is unavailable. Keep evidence available independently of brief generation.

### Demo fixtures

`demo_scenarios.py` defines 25 active fictional calls. Juniper Lantern Unit 307 receives 3 of its building’s 40 archived calls. Slate Finch Unit B204 receives 2 of 40, excluding A204. These cases are useful regression checks for same-building isolation. After changing the fixtures, run `python demo_scenarios.py` to regenerate the standalone HTML data, then `python demo_scenarios.py --check`.

## Driving and parked views

At the 1280 × 800 demo target, keep the driving layout ordered by location, main alert, current facts, and controls. Use a green address sign (`#00613a`), red critical alert (`#b80f24`), yellow dispatch update (`#ffd200`), and blue Ask control (`#1550c4`). Use icons and text along with color. Keep **Play**, **Ask**, and **Details** visible at that target. Use locally available Overpass where possible, with Helvetica or Arial fallback. Keep fonts, CSS, and JavaScript local.

| State | Expected behavior |
| --- | --- |
| Brief generating | Show the raw dispatch note and deterministic alerts immediately. |
| New call | Make it active, start brief generation, and wait for officer-initiated playback. |
| Dispatcher correction | Show the original update text promptly and stop stale audio. Discard older requests or responses when the call or revision changes. |
| Playback | Space starts or stops driving-view audio, including audio still starting. Preserve normal Space behavior in inputs and on focused controls. Voice speed defaults to 1.2×, persists in the browser, and applies on the next play. |
| Alerts | Distinguish “No alerts on file” from “Couldn’t check alerts.” Keep source dates and access to cited records. |
| Connection lost | Keep the last live call visible with the last-contact time. Let the officer choose scripted backup explicitly. |

Use parked details for typed questions, the full alert list, and raw source verification. Clicking a citation selects the source card and highlights its verbatim excerpt. Both views share the active call and its evidence.

## Optional speech and maps

Copy `.env.example` to the ignored root `.env` and fill only the settings needed. Restart after changes. Use `MDT_OFFLINE=1` to disable external features without removing keys. Keep the ElevenLabs key server-side, scoped to speech-to-text and text-to-speech. Only a Mapbox public `pk.` token may reach the browser. Never put secret values in HTML, JavaScript, mockups, tracked files, or logs. Rotate an exposed secret at the provider. Verify ignore rules with `git check-ignore -v -- .env References/ui-kit/mockup/config.js` and use a redacted secret check when reviewing history.

- **Voice questions:** The officer opens **Ask** before recording starts. ElevenLabs transcribes the recording. The local `/api/ask` endpoint answers from evidence, and ElevenLabs can read the answer aloud. Show the question, answer, and citation. After a cited spoken answer, reopen the microphone briefly for a follow-up. Silence, cancellation, a call change, or a correction ends the session. Show clear microphone errors and offer typed questions in Details. The current cloud defaults are `eleven_flash_v2_5` for speech and `scribe_v2` for transcription. Keep browser-local speech available offline.
- **Map:** Use Mapbox Static Images for the selected public demo building. Keep its attribution visible. Omit the pin and reclaim map space when coordinates or service access are unavailable. Do not pin individual units or infer entrances, vehicle locations, or people from the map.

## Verification

Run these checks before handing off changes:

```powershell
.\.venv\Scripts\python.exe -m unittest -v test_mdt
.\.venv\Scripts\python.exe demo_scenarios.py --check
git diff --check
```

For multi-phase work, verify each phase on its own and report the results at the requested checkpoints. For integration changes, exercise the paths affected:

- Confirm Juniper Lantern Unit 307 returns 3 of 40 and Slate Finch B204 returns 2 of 40. Try alternate street and unit spelling, an unspecified unit, and a new call at a known address. Verify old same-unit calls remain available without leaking neighbors.
- Verify a dispatcher correction appears within two seconds on a visible driving tab without waiting for inference and stops previous playback. Check that a new call starts generating silently.
- Check exact citations, limited observations, clearly labeled historical facts, an unanswered question, and the distinction between no alerts and an alert-check failure.
- Disable internet and verify the brief stays playable and typed questions remain available. Test microphone denial, silence, the map without coordinates, and a localhost disconnect. Check that live inference falls back gracefully if Ollama stops. Treat five seconds of generation as a warm-model demo target rather than a guarantee.
- Exercise optional cloud calls with mock responses first. Use configured keys and only fictional data for a deliberately authorized live provider check.
