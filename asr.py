import io
import sounddevice as sd
import soundfile as sf
import numpy as np
import librosa
from faster_whisper import WhisperModel
from config import WHISPER_MODEL, WHISPER_DEVICE, WHISPER_DTYPE, SAMPLE_RATE, CHANNELS

# singleton to avoid repeated loading
_model = None

def get_model() -> WhisperModel:
    global _model
    if _model is None:
        print(f"Loading Whisper {WHISPER_MODEL} on {WHISPER_DEVICE}...")
        _model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_DTYPE,
        )
    return _model


def record_audio(duration: float = 5.0) -> np.ndarray:
    """Hold to Record, Release to Send numpy array."""
    print(f"Recording {duration}s... speak now")
    audio = sd.rec(
        int(duration * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
    )
    sd.wait()
    audio = audio.flatten()
    # normalize to [-1, 1], as required by Whisper
    max_val = np.abs(audio).max()
    if max_val > 0:
        audio = audio / max_val
    return audio.flatten()


def transcribe(audio: np.ndarray, language: str = "en") -> dict:
    """
    Input: float32 numpy array (16kHz)
    Output: {"text": str, "language": str, "duration": float}
    """
    model = get_model()

    segments, info = model.transcribe(
        audio,
        language=language,
        beam_size=5,
        vad_filter=True,               # silence filtering to reduce hallucinations
        vad_parameters=dict(
            min_silence_duration_ms=400,
            speech_pad_ms=100,
        ),
        word_timestamps=False,
    )

    text = " ".join(s.text.strip() for s in segments)
    return {
        "text": text,
        "language": info.language,
        "duration": info.duration,
    }


def transcribe_file(path: str) -> dict:
    """transcribe from file path for testing"""
    audio, sr = sf.read(path, dtype="float32")
    if sr != SAMPLE_RATE:
        # simple resampling
        
        audio = librosa.resample(audio, orig_sr=sr, target_sr=SAMPLE_RATE)
    return transcribe(audio)