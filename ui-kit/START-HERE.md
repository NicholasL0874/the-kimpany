## Look first

Open `mockup/index.html` in Chrome. Press **Play brief**, try **Ask** and the sample questions, then **Send a correction**. The voices are real ElevenLabs recordings. To see the real map, paste your Mapbox token into `mockup/config.js`. Do step 1 below first if this folder is inside your project.

## What's in here

| File | What it is |
| --- | --- |
| `mockup/` | Three driving layouts and a parked screen. Nothing to install. |
| `code/drive.html` | A working version of the recommended driving screen. |
| `code/voice_routes.py` | Speech to text and text to speech, through ElevenLabs. |
| `code/run_with_voice.py` | Starts your app with the new screen added. |
| `DESIGN.md` | Sizes, colors, wording rules, voice and map details. |
| `AI-PROMPT.md` | Paste this into Codex to have it do the work. |

## Try the working version

1. **Protect your keys first.** Your repo is public, and `.env` is not in `.gitignore` yet. Add these two lines to `.gitignore` and commit that before you add any keys:

   ```
   .env
   ui-kit/
   ```

   The second line matters because `mockup/config.js` can hold your Mapbox token. If a key ever does get pushed, delete it in ElevenLabs or Mapbox and make a new one. Removing it from the file is not enough, because git keeps the history.
2. Copy the files from `code/` into your project folder, next to `local_ollama_backend.py`.
3. Rename `env.example` to `.env` and fill in the two keys:
   - **ElevenLabs:** create a key with access to Text to Speech and Speech to Text only, and set a credit limit.
   - **Mapbox:** use a public token, which starts with `pk.`
4. Start Ollama as usual, then run this from your project folder:

   ```
   .\.venv\Scripts\python.exe run_with_voice.py
   ```

   On a Mac: `.venv/bin/python run_with_voice.py`
5. Open http://127.0.0.1:8000/drive and allow the microphone. Use that exact address, because browsers only allow the microphone on localhost or https.

There is nothing new to install. Your original screen is still at http://127.0.0.1:8000/, and the **Details** button opens it.

## How a question works

1. The officer taps **Ask** and talks. Recording stops when they stop talking.
2. ElevenLabs turns the speech into text.
3. Your `/api/ask` sends the text to your local model, which answers only from the records.
4. ElevenLabs reads the answer aloud, and the screen shows it with its source.
5. The microphone reopens for a few seconds for a follow-up. Silence ends the conversation.

## Good to know

- **Offline:** ElevenLabs and Mapbox need internet. Without it, the brief uses the computer's own voice, the map area says so, and questions are typed in Details. Your "100% offline" badge should only show when that is true.
- **Privacy:** spoken questions and the text read aloud go to ElevenLabs. Use made-up calls only.
- **Mac with Homebrew Ollama 0.40.8:** every brief failed with "structured output is unavailable", because that package lacks a library JSON mode needs. Ollama's own installer may avoid it. I have not tested that.
- **The map spot is a stand-in.** The demo addresses are made up, so the pin sits on Henderson City Hall.

## What was tested

The full loop ran in Chrome on a Mac with live ElevenLabs and Mapbox, and a recorded question played into the microphone. Also tested: a correction arriving, a new call, no keys, and a lost connection. That run used a stand-in for the local model. It has not been tested on Windows, in Safari or Firefox, or with real road noise.
