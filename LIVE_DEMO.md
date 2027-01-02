# Live demo · Pre-Arrival Brief // MDT

Use the officer view on the projector and the dispatcher console in a second tab or on a second display. All records and addresses in this exercise are fictional.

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
3. Turn Wi-Fi off and disconnect any Ethernet connection. Select **412 Sunset Vista Dr · Unit 204**. Wait for the first brief to generate so Ollama loads the model into memory. Look for **Local Ollama** or **From the notes, no AI**. The time beside it measures brief generation. It is separate from the spoken brief’s target duration of 10–15 seconds.
4. With focus on the driving view itself, press **Space** to play the ready brief. Press **Space** again to stop it. It also stops audio that is still starting. Space keeps its normal behavior in form fields and on focused controls. Playback uses an offline English voice when cloud speech is off or unavailable. If needed, install an English speech voice in Windows and restart the browser.
5. Click **Details** or **Parked view**. Click a citation and confirm the matching words are highlighted in the raw source. Open **Open dispatcher console ↗** and keep the console available for the live injection.

## Present the live workflow

| What to do | What to show |
| --- | --- |
| Start on **7400 Copper Basin Ave · Unit 214** in the driving view. Play the brief. | 8 of the building's 50 past records belong to this unit, and the officer hears one short summary. The yellow alert and **Weapons now** come from the records, not the AI. |
| Click **Details** and open a citation. | The parked view shows the matching words in the original record. Records from other units are left out. |
| In the dispatcher console, enter the sample call below and click **Send new call**. Return to the driving view. | A new dispatch starts brief generation immediately. The local model combines the new CAD record with past calls and reports at the same unit. The brief waits for **Space**. |
| In the dispatcher console, keep the new call selected. Paste the sample update and click **Send update**. | The newest raw note appears promptly and previous playback stops while the updated brief generates. |
| Press **Space** to play the updated brief and open its first citation in Details. | The correction is attributed to the dispatcher’s update. The earlier report is still available in the source drawer. |
| Send a second call to Unit 204. | The first call now appears under past records. |
| Optionally use **Add a past report** in the dispatcher console. | The report joins the unit's history and the brief is rewritten. |
| Optionally select **Latest dispatch?** or **Prior weapons?**. | A supported answer links to the exact source. If the records do not establish an answer, the app says so. |

### Call to enter

| Field | Value |
| --- | --- |
| Number | `412` |
| Street | `Sunset Vista Dr` |
| Unit / suite | `204` |
| Call type | `Reported domestic disturbance` |
| Priority | `1` |

**Initial CAD note**

```text
415-D. RP reports two adults arguing at the front door. RP reports a loud crash. RP has not seen an injury or a weapon.
```

**Dispatcher update**

```text
CORRECTION: RP now reports the crash came from a dropped flowerpot. RP reports both adults are now outside the unit. RP has not seen an injury.
```

The selected call controls where an update goes. `204`, `Unit 204` and `Apt 204` all work, and so do `Drive` and `Dr`. Leave it blank only for a call without a unit. The app keeps those records at the address level.

## Recover during the demo

- If the first live brief is slow, point to the database alerts and source notes while the model runs. Inference time depends on the presentation machine.
- If **Brief unavailable** appears, check that Ollama is running and `ollama list` shows `qwen3.5:4b`. After restarting Ollama, reselect the call to retry. Raw evidence remains visible while the local backend is reachable.
- If the backend disconnects during a live call, the screen keeps that call visible and labels the connection loss. Press **Live** to reconnect or choose **Backup (scripted)** explicitly. Use the hosted app for dispatch writes.
- If audio is unavailable, show the script and its citations on screen. Playback is manual, so an incoming update never starts audio on its own.
- For a fresh rehearsal database, stop the backend and set `$env:MDT_DB = "$PWD\rehearsal-2.sqlite3"` to an unused filename before restarting. The prior database remains available. Run `Remove-Item Env:MDT_DB` to return to the default `mock_police.db`.
