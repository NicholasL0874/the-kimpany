"""ElevenLabs voice for the Pre-Arrival Brief app.

  speech -> /api/voice/transcribe -> text -> /api/ask (your local model) -> text -> /api/voice/speak -> audio

ElevenLabs only listens and speaks. It never decides what the answer is.
The API key stays in this process and is never sent to the browser.
"""
import hashlib
import os
from collections import OrderedDict
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field


def load_env(path=Path(__file__).resolve().parent / ".env"):
    """Read KEY=value lines from .env. Real environment variables win."""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and not key.lstrip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env()
ELEVEN = "https://api.elevenlabs.io/v1"
VOICE = os.environ.get("ELEVENLABS_VOICE_ID") or "EXAVITQu4vr4xnSDxMaL"  # Sarah
TTS_MODEL = os.environ.get("ELEVENLABS_TTS_MODEL") or "eleven_v4_turbo"
STT_MODEL = os.environ.get("ELEVENLABS_STT_MODEL") or "scribe_v2"
MAX_AUDIO = 2_000_000  # bytes; far more than a 12 second question
CACHE_SIZE = 64
_cache = OrderedDict()


def same_machine(request: Request):
    """The main app allows every origin (CORS *). Without this check, any website
    open in the browser could spend your ElevenLabs credits through localhost."""
    origin = request.headers.get("origin")
    if origin and urlsplit(origin).hostname not in {"127.0.0.1", "localhost"}:
        raise HTTPException(403, "Voice is only available to the local app.")


router = APIRouter(prefix="/api/voice", dependencies=[Depends(same_machine)])


class Speech(BaseModel):
    text: str = Field(min_length=1, max_length=900)


def headers():
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise HTTPException(503, "ELEVENLABS_API_KEY is not set.")
    return {"xi-api-key": key}


async def eleven(path, **kwargs):
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.post(ELEVEN + path, headers=headers(), **kwargs)
    except httpx.HTTPError as error:
        raise HTTPException(503, f"ElevenLabs is unreachable ({type(error).__name__}).") from error
    if response.is_error:
        print("ElevenLabs", response.status_code, response.text[:300], flush=True)
        raise HTTPException(502, f"ElevenLabs returned {response.status_code}.")
    return response


@router.get("/config")
def config():
    """Mapbox tokens that start with pk. are made to be used in a web page."""
    token = os.environ.get("MAPBOX_TOKEN", "")
    return {"voice": bool(os.environ.get("ELEVENLABS_API_KEY")),
            "mapbox_token": token if token.startswith("pk.") else ""}


@router.post("/speak")
async def speak(speech: Speech):
    key = hashlib.sha256(f"{VOICE}|{TTS_MODEL}|{speech.text}".encode()).hexdigest()
    if key not in _cache:
        response = await eleven(f"/text-to-speech/{VOICE}", params={"output_format": "mp3_44100_64"},
                                json={"text": speech.text, "model_id": TTS_MODEL})
        _cache[key] = response.content
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    _cache.move_to_end(key)
    return Response(_cache[key], media_type="audio/mpeg")


@router.post("/transcribe")
async def transcribe(request: Request):
    """The request body is the raw recording from the browser's MediaRecorder."""
    audio = bytearray()
    async for chunk in request.stream():
        audio += chunk
        if len(audio) > MAX_AUDIO:
            raise HTTPException(413, "Recording is too long.")
    if not audio:
        raise HTTPException(400, "No audio received.")
    kind = request.headers.get("content-type", "audio/webm")
    response = await eleven("/speech-to-text",
                            data={"model_id": STT_MODEL, "language_code": "en", "tag_audio_events": "false"},
                            files={"file": ("question", bytes(audio), kind)})
    return {"text": response.json().get("text", "").strip()}
