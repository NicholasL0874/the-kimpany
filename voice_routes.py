"""Optional cloud speech for fictional demo calls. Ollama handles all answers."""
import os
from urllib.parse import quote, urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

ELEVENLABS = "https://api.elevenlabs.io/v1"
AUDIO_TYPES = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/wav": "wav"}
MAX_AUDIO_BYTES = 2_000_000
SETTINGS = {
    "MDT_OFFLINE", "ELEVENLABS_API_KEY", "ELEVENLABS_VOICE_ID",
    "ELEVENLABS_TTS_MODEL", "ELEVENLABS_STT_MODEL", "MAPBOX_TOKEN",
}


def local_settings(path):
    """Read only supported settings, with process environment taking precedence."""
    file_values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() in SETTINGS:
                file_values[key.strip()] = value.strip().strip("\"'")
    return {key: os.environ.get(key, file_values.get(key, "")) for key in SETTINGS}


def local_browser(request: Request):
    """Paid routes accept requests only from their own loopback app."""
    host = urlsplit(str(request.base_url)).hostname
    origin = request.headers.get("origin")
    if host not in {"127.0.0.1", "localhost", "::1"} or (
        origin is not None and origin != str(request.base_url).rstrip("/")
    ) or request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}:
        raise HTTPException(403, "Open the driving view from its localhost address.")


router = APIRouter(prefix="/api/voice", dependencies=[Depends(local_browser)])


class Speech(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    text: str = Field(min_length=1, max_length=900)
    # ElevenLabs speaks at 0.7 to 1.2 times normal speed. The browser adds the rest.
    speed: float = Field(default=1.0, ge=0.7, le=1.2)


def online(settings):
    return settings["MDT_OFFLINE"].lower() not in {"1", "true", "yes"}


def public_map_token(settings):
    value = settings["MAPBOX_TOKEN"]
    return value if online(settings) and value.startswith("pk.") else ""


@router.get("/config")
def config(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    settings = request.app.state.integrations
    return {"voice": online(settings) and bool(settings["ELEVENLABS_API_KEY"]),
            "mapbox_token": public_map_token(settings)}


async def elevenlabs(request, path, **kwargs):
    settings = request.app.state.integrations
    key = settings["ELEVENLABS_API_KEY"]
    if not online(settings) or not key:
        raise HTTPException(503, "Online voice is disabled. Use the local voice or type in Details.")
    try:
        response = await request.app.state.cloud.post(
            ELEVENLABS + path, headers={"xi-api-key": key}, **kwargs
        )
    except httpx.HTTPError:
        raise HTTPException(503, "ElevenLabs is unreachable.") from None
    if response.is_error:
        raise HTTPException(502, "ElevenLabs could not process the request.")
    return response


@router.post("/speak")
async def speak(speech: Speech, request: Request):
    settings = request.app.state.integrations
    voice_id = settings["ELEVENLABS_VOICE_ID"] or "WQP7cQUF5aAS6Axh5yaa"
    response = await elevenlabs(
        request, "/text-to-speech/" + quote(voice_id, safe=""),
        params={"output_format": "mp3_44100_128"},
        json={"text": speech.text, "model_id": settings["ELEVENLABS_TTS_MODEL"] or "eleven_flash_v2_5",
              "voice_settings": {"speed": speech.speed}},
    )
    if not response.headers.get("content-type", "").startswith("audio/") or not response.content:
        raise HTTPException(502, "ElevenLabs returned no playable audio.")
    return Response(response.content, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@router.post("/transcribe")
async def transcribe(request: Request, response: Response):
    kind = request.headers.get("content-type", "").split(";")[0].strip().lower()
    extension = AUDIO_TYPES.get(kind)
    if not extension:
        raise HTTPException(415, "Unsupported recording format.")
    audio = bytearray()
    async for chunk in request.stream():
        if len(audio) + len(chunk) > MAX_AUDIO_BYTES:
            raise HTTPException(413, "Recording is too long.")
        audio.extend(chunk)
    if not audio:
        raise HTTPException(400, "No audio received.")
    settings = request.app.state.integrations
    result = await elevenlabs(
        request, "/speech-to-text",
        data={"model_id": settings["ELEVENLABS_STT_MODEL"] or "scribe_v2", "language_code": "en"},
        files={"file": ("question." + extension, bytes(audio), kind)},
    )
    try:
        transcript = result.json()["text"]
        if not isinstance(transcript, str):
            raise ValueError
    except (KeyError, ValueError, TypeError):
        raise HTTPException(502, "ElevenLabs returned no usable transcript.") from None
    response.headers["Cache-Control"] = "no-store"
    return {"text": transcript.strip()[:250]}
