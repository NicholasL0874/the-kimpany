Add a new driving screen with voice and a map to this project. Read these first: `AGENTS.md`, `LIVE_DEMO.md`, `local_ollama_backend.py`, `ui-kit/DESIGN.md`, then `ui-kit/code/`. Open `ui-kit/mockup/index.html` to see the target look.

`AGENTS.md` says 100% offline with no outside services. I am changing that rule on purpose: ElevenLabs and Mapbox are allowed as optional extras. The app must still work without them or without internet. Update `AGENTS.md` to say so. All its other rules still apply.

Work one phase at a time. After each, run it, show me what you checked, and wait for my OK.

**Phase 1: safety first.** Add `.env` and `ui-kit/` to `.gitignore`, and confirm with `git check-ignore` that `.env` and `ui-kit/mockup/config.js` are both ignored. Do this before any key is added. Never print, log, commit or put an API key in HTML or JavaScript. The Mapbox public token is the only one the browser may receive.

**Phase 2: driving screen.** Add the files from `ui-kit/code/` and serve `drive.html` at `/drive`. Keep the current screen at `/` as the parked view. Check it with voice and map turned off.

**Phase 3: voice.** Connect `voice_routes.py`. The flow is: microphone, ElevenLabs speech to text, the existing `/api/ask` with the local Ollama model, ElevenLabs text to speech. ElevenLabs must never answer questions itself. Keep the computer's own voice as the backup.

**Phase 4: conversation.** After each answer, reopen the microphone for a few seconds. The example passes the previous question inside the question text. Replace that with a proper optional `previous_question` and `previous_answer` on `/api/ask`, used only to understand the new question. Every answer still needs a real quote from a record.

**Phase 5: map.** Add optional `longitude` and `latitude` to `master_locations`, with a safe upgrade for existing databases. Use made-up calls on public buildings, never a real home. If there are no coordinates, show no pin.

**Phase 6: fix the known problems** listed at the end of `ui-kit/DESIGN.md`, starting with address spelling hiding alerts. Write tests for that one.

Check all of these before you call it done:

- A dispatcher update appears within 2 seconds, without waiting for the AI, and stops old audio.
- "Caller has not seen a weapon" is never shortened to "no weapons".
- "No alerts on file" and "Couldn't check alerts" look different.
- With internet off, the brief still plays and the screen says what isn't available.
- With the microphone blocked, the screen says so.
- A question the records can't answer gets "the records don't say", not a guess.
- `git status` and `git log -p` show no keys.
