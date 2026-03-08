# server/ai/tts.py
import io
import os
import soundfile as sf
from kokoro_onnx import Kokoro

_model = None


def load_model():
    global _model
    if _model is None:
        print("[TTS] Loading Kokoro model...")
        _model = Kokoro("kokoro-v1.9.onnx", "voices-v1.0.bin")
        print("[TTS] Model ready.")
    return _model


def synthesize(text: str, language: str, voice_sample_path: str = None) -> bytes:
    if not text.strip():
        return b""

    model = load_model()

    voice_map = {
        "en": "af_heart",
        "es": "ef_dora",
        "fr": "ff_siwis",
        "ja": "jf_alpha",
        "zh": "zf_xiaobei",
        "ko": "kf_bella",
        "pt": "pf_dora",
        "de": "af_heart",
        "ru": "af_heart",
    }

    voice = voice_map.get(language, "af_heart")
    samples, sample_rate = model.create(text, voice=voice, speed=1.0)

    buffer = io.BytesIO()
    sf.write(buffer, samples, sample_rate, format="WAV")
    buffer.seek(0)
    return buffer.read()


def get_voice_sample_path(username: str) -> str | None:
    path = os.path.join("models", "voices", f"{username}.wav")
    return path if os.path.exists(path) else None