# Live demo · Pre-Arrival Brief // MDT

Use the officer view on the projector and the dispatcher console in a second tab or on a second display. All incident and person records are fictional. The mapped civic plaza is a public backdrop.

## Set up before presentation day

From the `the-kimpany` folder, use a full Python 3.11 or later installation and an installed Ollama desktop app or CLI. Installing packages or downloading a missing model requires a connection. Once both steps are complete, the demo runs over localhost.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama list
```

On a Mac, use `python3 -m venv .venv`, then `.venv/bin/python` wherever this guide says `.\.venv\Scripts\python.exe`.

Start Ollama if it is stopped. On a machine without the Ollama desktop app running, use `ollama serve` in a separate terminal. If `qwen3.5:4b` is missing from `ollama list`, run `ollama pull qwen3.5:4b` while connected.

## Optional ElevenLabs and Mapbox

The app starts without keys. To enable either service, create a local `.env` in the project root. In PowerShell this copies the template without overwriting a file you already have:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
git check-ignore -v -- .env
```

Open `.env` locally and fill in `ELEVENLABS_API_KEY` and/or `MAPBOX_TOKEN`. Use an ElevenLabs key authorized for speech synthesis and transcription, and a Mapbox public token beginning with `pk.` that can use the Static Images API. Restart the backend after editing the file. Keep actual values out of the HTML, `.env.example`, and the tracked UI-kit mockup. To rehearse offline with the same file, set `MDT_OFFLINE=1` and restart.

When online voice is configured, ElevenLabs receives the fictional text you explicitly play and microphone audio from a voice question. Ollama generates the answers locally. The map sends the selected public demo coordinates to Mapbox. Select **240 S Water St** to exercise the map. A call without coordinates shows no pin.

To demonstrate a spoken question, click **Ask**, allow the microphone, then ask “What does the latest dispatch note report?” Click **Done** when finished. A cited answer is read aloud and then the microphone opens briefly for a follow-up. Let the microphone time out in silence or cancel it from the same button. The default offline workflow keeps typed questions in **Details**.

## Start and rehearse offline

1. From the project folder, start the backend and leave the terminal running.

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn local_ollama_backend:app --host 127.0.0.1 --port 8000
   ```

2. Open [the driving view](http://127.0.0.1:8000/drive) in Chrome or Edge. The [parked view](http://127.0.0.1:8000/) includes citations and typed questions. The HTML also opens directly for the scripted backup.
3. Turn Wi-Fi off and disconnect any Ethernet connection. Select **1864 Juniper Lantern Dr · Unit 307**. Wait for the first brief to generate so Ollama loads the model into memory. Look for **Local Ollama** or **From the notes, no AI**. The time beside it measures brief generation. Playback duration depends on the brief and the selected voice speed.
4. Set **Voice speed** in the header. It starts at **1.2×**, applies on the next play, and is saved in the browser. With focus on the driving view itself, press **Space** to start or stop the brief. Space keeps its normal behavior in form fields and on focused controls. Playback uses a local English voice when cloud speech is off or unavailable.
5. Click **Details** or **Parked view**. Click a citation and confirm the matching words are highlighted in the raw source. Open **Open dispatcher console ↗** and keep the console available for the live injection.

## Present the live workflow

| What to do | What to show |
| --- | --- |
| Start on **1864 Juniper Lantern Dr · Unit 307**. Play the brief. | The building has 40 archived calls. Only 3 are at Unit 307, so Ollama receives the current note and those three records. Point out the difference between the caller's report and what has been observed. |
| Switch to **5518 Slate Finch Ave · Unit B204**. | The building also has 40 archived calls. Only 2 belong to B204. The report at similar-looking A204 is excluded. |
| Click **Details** and open a citation. | The parked view shows the matching words in the original record. Records from other units are left out. |
| In the dispatcher console, enter the sample call below and click **Send new call**. Return to the driving view. | A new dispatch starts brief generation immediately. The local model combines the new CAD record with past calls and reports at the same unit. The brief waits for **Space**. |
| In the dispatcher console, keep the new call selected. Paste the sample update and click **Send update**. | The newest raw note appears promptly and previous playback stops while the updated brief generates. |
| Press **Space** to play the updated brief and open its first citation in Details. | The correction is attributed to the dispatcher’s update. The earlier report is still available in the source drawer. |
| Send a second call to the same unit. | The first call now appears under past records. |
| Optionally use **Add a past report** in the dispatcher console. | The report joins the unit's history and the brief is rewritten. |
| Optionally select **Latest dispatch?** or **Prior weapons?**. | A supported answer links to the exact source. If the records do not establish an answer, the app says so. |

### Call to enter

| Field | Value |
| --- | --- |
| Number | `1864` |
| Street | `Juniper Lantern Dr` |
| Unit / suite | `307` |
| Call type | `Reported attempt to enter an apartment` |
| Priority | `1` |

**Initial CAD note**

```text
406Z. RP reports the front door handle moving and three knocks in quick succession. RP has not seen anyone.
```

**Dispatcher update**

```text
UPDATE: Maintenance reports a loose latch knocking against the shared metal gate. Maintenance reports no visible damage to Unit 307's door. RP has not seen anyone at the door.
```

For the exact **3 of 40** walkthrough, post the update directly to the seeded Unit 307 call. Injecting the sample as a new call adds the original seeded call to the history. The selected call controls where an update goes. `307`, `Unit 307` and `Apt 307` all work, as do `Drive` and `Dr`. Leave the field blank only for a call without a unit.

The prior welfare record contains the resident’s self-disclosed diagnosis. That history does not establish whether anyone was at the door. The update adds maintenance’s observations, and the brief should preserve the uncertainty. The fictional dispatch structure follows [public 911 call-taking guidance](https://raleighnc.gov/emergency-communications-911/services/what-expect-when-calling-911), the local Henderson code glossary, and [NIMH’s schizophrenia background](https://www.nimh.nih.gov/health/publications/schizophrenia).

### Other useful scenarios

| Call to select | What it shows |
| --- | --- |
| **240 S Water St · Civic plaza** | Child reported separated from a guardian, plus the optional public-site map pin. |
| **3472 Pumice Thread Blvd · Unit D** | An alarm with a limited camera view and different explanations from two separate prior incidents. |
| **6380 Mica Weave St · Unit 315** | A 911 disconnect with an unanswered callback. A past accidental dial supplies no answer about the new call. |
| **812 Salt Ember Blvd · Unit A** | Smoke reported by a caller outside, unknown occupancy, and a dated access alert. |
| **4226 Indigo Mesquite Ave · Transit platform** | The caller says they saw a knife. The brief can distinguish that report from a confirmed observation by a responder. |

Startup replaces the previous built-in cases. Calls created in the dispatcher console and user-entered reports are retained. If you had added a note to an old built-in call, that call is retained as history and no longer appears in the call picker.

## Recover during the demo

- If the first live brief is slow, point to the database alerts and source notes while the model runs. Inference time depends on the presentation machine.
- If **Brief unavailable** appears, check that Ollama is running and `ollama list` shows `qwen3.5:4b`. After restarting Ollama, reselect the call to retry. Raw evidence remains visible while the local backend is reachable.
- If the backend disconnects during a live call, the screen keeps that call visible and labels the connection loss. Press **Live** to reconnect or choose **Backup (scripted)** explicitly. Use the hosted app for dispatch writes.
- If audio is unavailable, show the script and its citations on screen. Playback is manual, so an incoming update never starts audio on its own.
- For a fresh rehearsal database, stop the backend and set `$env:MDT_DB = "$PWD\rehearsal-2.sqlite3"` to an unused filename before restarting. The prior database remains available. Run `Remove-Item Env:MDT_DB` to return to the default `mock_police.db`.
