import asyncio
import tempfile
import os
import edge_tts
import sounddevice as sd
import soundfile as sf
from config import TTS_VOICE, TTS_RATE


async def _synthesize(text: str, output_path: str):
    communicate = edge_tts.Communicate(text, TTS_VOICE, rate=TTS_RATE)
    await communicate.save(output_path)


def speak(text: str):
    """Text-to-Speech with Instant Playback"""
    if not text.strip():
        return

    # write to temporary file
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        tmp_path = f.name

    try:
        asyncio.run(_synthesize(text, tmp_path))
        audio, sr = sf.read(tmp_path)
        sd.play(audio, sr)
        sd.wait()
    finally:
        os.unlink(tmp_path)


def speak_async(text: str):
    """Non-blocking version: Playback in a background thread."""
    import threading
    threading.Thread(target=speak, args=(text,), daemon=True).start()