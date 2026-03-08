# server/ai/stt.py
from faster_whisper import WhisperModel
import numpy as np

_model = None


def load_model(size: str = "base"):
    """Load Whisper model once and reuse it."""
    global _model
    if _model is None:
        print(f"[STT] Loading Whisper model: {size}")
        _model = WhisperModel(size, device="cpu", compute_type="int8")
        print("[STT] Model ready.")
    return _model


def transcribe(audio_bytes: bytes, language: str = None) -> dict:
    """
    Transcribe raw audio bytes to text.
    audio_bytes: raw PCM 16-bit mono 16kHz bytes
    language: ISO code like 'en', 'ja', 'es' — None = auto detect
    Returns: { "text": str, "language": str, "confidence": float }
    """
    model = load_model()

    # Convert raw bytes to numpy float32 array
    audio_np = (
        np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    )

    segments, info = model.transcribe(
        audio_np,
        language=language,
        vad_filter=True,           # skip silence automatically
        vad_parameters=dict(
            min_silence_duration_ms=300
        )
    )

    text = " ".join([seg.text.strip() for seg in segments])

    return {
        "text": text,
        "language": info.language,
        "confidence": round(info.language_probability, 2)
    }
