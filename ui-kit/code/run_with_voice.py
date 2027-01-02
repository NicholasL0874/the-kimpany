"""Starts the existing app with the new driving screen added. Nothing in the app changes.

    python run_with_voice.py      then open http://127.0.0.1:8000/drive
"""
from pathlib import Path

import uvicorn
from fastapi.responses import FileResponse

from local_ollama_backend import app
from voice_routes import router

ROOT = Path(__file__).resolve().parent
app.include_router(router)


@app.get("/drive", include_in_schema=False)
def drive():
    return FileResponse(ROOT / "drive.html")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
