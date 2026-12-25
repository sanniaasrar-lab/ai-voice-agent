"""Speech layer: speech-to-text (STT) and text-to-speech (TTS) abstractions.

Offline mode (default, no API key):
    TextInputSTT  -> typed text stands in for recognised speech
    ConsoleTTS    -> the reply is printed as "spoken text"

Real voice mode (optional, needs OPENAI_API_KEY):
    WhisperSTT    -> OpenAI Whisper transcription of an audio file
    OpenAITTS     -> OpenAI text-to-speech saved to an mp3 file

The rest of the agent only talks to these interfaces, so swapping
offline text for real voice needs no changes in the dialogue logic.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod


class SpeechToText(ABC):
    @abstractmethod
    def transcribe(self, source: str) -> str:
        """Turn speech (audio path or typed text) into text."""


class TextToSpeech(ABC):
    @abstractmethod
    def speak(self, text: str) -> str:
        """Speak text; returns where the speech went (console or file)."""


class TextInputSTT(SpeechToText):
    """Offline STT: the input string is already text."""

    def transcribe(self, source: str) -> str:
        return source.strip()


class ConsoleTTS(TextToSpeech):
    """Offline TTS: print the reply as spoken text."""

    def speak(self, text: str) -> str:
        print(f"Agent (voice): {text}")
        return "console"


class WhisperSTT(SpeechToText):
    """Real STT via OpenAI Whisper. Requires OPENAI_API_KEY."""

    def __init__(self, model: str = "whisper-1"):
        self.model = model

    def transcribe(self, source: str) -> str:
        from openai import OpenAI  # imported lazily; not needed offline

        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        with open(source, "rb") as audio:
            result = client.audio.transcriptions.create(
                model=self.model, file=audio
            )
        return result.text.strip()


class OpenAITTS(TextToSpeech):
    """Real TTS via OpenAI. Requires OPENAI_API_KEY."""

    def __init__(self, model: str = "tts-1", voice: str = "alloy",
                 output_path: str = "reply.mp3"):
        self.model = model
        self.voice = voice
        self.output_path = output_path

    def speak(self, text: str) -> str:
        from openai import OpenAI  # imported lazily; not needed offline

        client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        audio = client.audio.speech.create(
            model=self.model, voice=self.voice, input=text
        )
        audio.write_to_file(self.output_path)
        return self.output_path


def make_speech(online: bool = False):
    """Return (stt, tts). Online only when asked AND a key is present."""
    if online and os.getenv("OPENAI_API_KEY"):
        return WhisperSTT(), OpenAITTS()
    return TextInputSTT(), ConsoleTTS()
