# -*- coding: utf-8 -*-
"""Unit tests for Groq Whisper voice transcription service."""

import pytest
from core.voice_service import get_groq_api_key, transcribe_audio


def test_voice_service_key_retrieval():
    key = get_groq_api_key()
    assert key.startswith("gsk_")
    assert len(key) > 20


def test_voice_service_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        transcribe_audio("non_existent_voice_file.ogg")


def test_voice_service_invalid_type_raises():
    with pytest.raises(TypeError):
        transcribe_audio(12345)  # type: ignore

