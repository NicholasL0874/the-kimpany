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

## Start and rehearse offline

1. From the project folder, start the backend and leave the terminal running.

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn local_ollama_backend:app --host 127.0.0.1 --port 8000
   ```

2. Open [the officer view](http://127.0.0.1:8000/) in Chrome or Edge. It opens in the driving view and connects to the live AI by itself. The HTML also opens directly and falls back to the scripted backup.
3. Turn Wi-Fi off and disconnect any Ethernet connection. Check that the bottom of the driving view says **Written by the local AI**, not **Scripted backup**. Select **412 Sunset Vista Dr · Unit 204**. Wait for the first brief to generate so Ollama loads the model into memory. The time beside it measures brief generation. It is separate from the spoken brief’s target duration of 10–15 seconds.
4. Click **Play brief** and time the rehearsal on the presentation computer. Press **Space** outside an input field midway through playback and verify that audio stops. Playback uses an offline English voice exposed by the browser. If none is available, install an English speech voice in Windows before going offline and restart the browser. Try the other browser if your voice is missing.
5. Click **Detail view**. Click a citation and confirm the matching words are highlighted in the raw source. Open **Open dispatcher console ↗** and keep the console available for the live injection.

## Present the live workflow

| What to do | What to show |
| --- | --- |
| Start on **7400 Copper Basin Ave · Unit 214** in the driving view. Play the brief. | 8 of the building's 50 past records belong to this unit, and the officer hears one short summary. The yellow alert and **Weapons now** come from the records, not the AI. |
| Click **Full records (when parked)** and open a citation. | The detail view shows the matching words in the original record. Records from other units are left out. |
| In the dispatcher console, enter the sample call below and click **Send new call**. Return to the officer view and click **Open call** on the new-call banner. | A new dispatch arrives without a browser refresh. The new CAD record appears first. The local model combines that note with past calls and reports at the same unit and produces a fresh brief. |
| In the dispatcher console, keep the new call selected. Paste the sample update and click **Send update**. | The officer view shows a dispatcher-update banner within a polling interval, typically around 1.5 seconds for a visible tab. The newest raw note appears and the old playback stops while the updated brief generates. |
| Play the updated brief and open its first citation. | The correction is attributed to the dispatcher’s update. The earlier report is still available in the source drawer. |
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
- If the backend is unreachable, the officer view falls back to **Backup (scripted)**. Use its three scripted scenarios to show playback and citations. Press **Live** to reconnect. Sending calls requires **Live**.
- If audio is unavailable, show the script and its citations on screen. Playback is manual, so an incoming update never starts audio on its own.
- For a fresh rehearsal database, stop the backend and set `$env:MDT_DB = "$PWD\rehearsal-2.sqlite3"` to an unused filename before restarting. The prior database remains available. Run `Remove-Item Env:MDT_DB` to return to the default `mock_police.db`.
