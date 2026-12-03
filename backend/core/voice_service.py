from __future__ import annotations
# -*- coding: utf-8 -*-
"""Groq Whisper Persian Voice Transcription Service.

Transcribes Telegram and app voice notes into Persian text using Groq's
Whisper Large V3 API with zero latency and ultra-high accuracy.
"""


import io
import os
import sys
from pathlib import Path
from typing import Optional, Union

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_ENV = Path(__file__).resolve().parent.parent / ".env"

if DEFAULT_ENV.exists():
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=DEFAULT_ENV, override=False)

GROQ_API_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
DEFAULT_MODEL = "whisper-large-v3-turbo"


def get_groq_api_key() -> str:
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        # Check ~/.hermes/.env as fallback
        hermes_env = Path(os.path.expanduser(r"~\AppData\Local\hermes\.env"))
        if hermes_env.exists():
            for line in hermes_env.read_text(encoding="utf-8").splitlines():
                if line.startswith("GROQ_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    return key


def transcribe_audio(
    audio_data_or_path: Union[str, Path, bytes, io.BytesIO],
    filename: str = "voice.ogg",
    language: str = "fa",
    prompt: str = "دستورات تریدینگ، کریپتو، صرافی و معاملات پلتفرم IBO-TS",
    model: str = DEFAULT_MODEL,
    timeout: float = 30.0,
) -> str:
    """Transcribe audio into text via Groq Whisper API.

    Args:
        audio_data_or_path: File path or raw bytes of audio (ogg, mp3, m4a, wav).
        filename: Name for the multipart payload (e.g. voice.ogg).
        language: ISO-639-1 code (default 'fa' for Persian).
        prompt: Context words to bias the Whisper model towards trading vocabulary.
        model: Whisper model variant on Groq.
        timeout: Network timeout in seconds.

    Returns:
        Transcribed text string.
    """
    key = get_groq_api_key()
    if not key:
        raise ValueError("GROQ_API_KEY is not configured in backend/.env or hermes/.env")

    if isinstance(audio_data_or_path, (str, Path)):
        p = Path(audio_data_or_path)
        if not p.exists():
            raise FileNotFoundError(f"Audio file not found: {p}")
        with open(p, "rb") as f:
            content = f.read()
        filename = p.name
    elif isinstance(audio_data_or_path, io.BytesIO):
        content = audio_data_or_path.getvalue()
    elif isinstance(audio_data_or_path, bytes):
        content = audio_data_or_path
    else:
        raise TypeError("audio_data_or_path must be a Path, string path, or bytes")

    files = {
        "file": (filename, content, "audio/ogg"),
    }
    data = {
        "model": model,
        "language": language,
        "prompt": prompt,
        "response_format": "text",
    }
    headers = {
        "Authorization": f"Bearer {key}",
        "User-Agent": "IBO-TS-Hermes/1.0",
    }

    with httpx.Client(timeout=timeout) as client:
        resp = client.post(GROQ_API_URL, headers=headers, data=data, files=files)
        resp.raise_for_status()
        return resp.text.strip()


async def transcribe_audio_async(
    audio_data_or_path: Union[str, Path, bytes, io.BytesIO],
    filename: str = "voice.ogg",
    language: str = "fa",
    prompt: str = "دستورات تریدینگ، کریپتو، صرافی و معاملات پلتفرم IBO-TS",
    model: str = DEFAULT_MODEL,
    timeout: float = 30.0,
) -> str:
    """Async variant of transcribe_audio."""
    key = get_groq_api_key()
    if not key:
        raise ValueError("GROQ_API_KEY is not configured in backend/.env or hermes/.env")

    if isinstance(audio_data_or_path, (str, Path)):
        p = Path(audio_data_or_path)
        if not p.exists():
            raise FileNotFoundError(f"Audio file not found: {p}")
        content = p.read_bytes()
        filename = p.name
    elif isinstance(audio_data_or_path, io.BytesIO):
        content = audio_data_or_path.getvalue()
    elif isinstance(audio_data_or_path, bytes):
        content = audio_data_or_path
    else:
        raise TypeError("audio_data_or_path must be a Path, string path, or bytes")

    files = {
        "file": (filename, content, "audio/ogg"),
    }
    data = {
        "model": model,
        "language": language,
        "prompt": prompt,
        "response_format": "text",
    }
    headers = {
        "Authorization": f"Bearer {key}",
        "User-Agent": "IBO-TS-Hermes/1.0",
    }

    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post(GROQ_API_URL, headers=headers, data=data, files=files)
        resp.raise_for_status()
        return resp.text.strip()

