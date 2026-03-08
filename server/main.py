# server/main.py
import random
import string
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from rooms import RoomManager
from ai.stt import transcribe
from ai.translate import translate
from ai.tts import synthesize, get_voice_sample_path

app = FastAPI(title="Inter Chatbox Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

manager = RoomManager()


# ──────────────────────────────────────────────
# Health check
# ──────────────────────────────────────────────

@app.get("/")
async def root():
    return {"status": "Inter Chatbox Server Running"}


# ──────────────────────────────────────────────
# Room management
# ──────────────────────────────────────────────

@app.post("/room/create")
async def create_room(password: str = ""):
    code = ''.join(random.choices(string.digits, k=6))
    manager.create_room(code, password)
    return {"code": code, "has_password": bool(password)}


@app.post("/room/join")
async def join_room(code: str, password: str = ""):
    result = manager.validate_room(code, password)
    return result


@app.websocket("/ws/{room_code}/{username}")
async def websocket_endpoint(websocket: WebSocket, room_code: str, username: str):
    await manager.connect(websocket, room_code, username)
    try:
        while True:
            data = await websocket.receive_json()
            await manager.broadcast(room_code, data, sender=username)
    except WebSocketDisconnect:
        manager.disconnect(websocket, room_code, username)
        await manager.broadcast(room_code, {
            "type": "system",
            "message": f"{username} left the room"
        })


# ──────────────────────────────────────────────
# Core audio pipeline
# ──────────────────────────────────────────────

@app.post("/process")
async def process_audio(
    audio: UploadFile = File(...),
    from_lang: str = Form(...),
    to_lang: str = Form(...),
    username: str = Form(""),
    text_only: bool = Form(False),
):
    """
    Full pipeline: audio → STT → translate → TTS → return audio
    - audio:     raw WAV file from client mic
    - from_lang: speaker's language code (e.g. 'en')
    - to_lang:   target language code (e.g. 'ja')
    - username:  used to look up voice clone sample
    - text_only: if True, skip TTS and return text only
    """
    audio_bytes = await audio.read()

    # Step 1: Speech to text
    stt_result = transcribe(audio_bytes, language=from_lang)
    original_text = stt_result["text"]
    detected_lang = stt_result["language"]

    if not original_text.strip():
        return {"original": "", "translated": "", "audio": None}

    # Step 2: Translate
    translated_text = translate(original_text, from_code=detected_lang, to_code=to_lang)

    # Step 3: TTS (skip if text_only mode)
    if text_only:
        return {
            "original": original_text,
            "translated": translated_text,
            "language": detected_lang,
        }

    voice_sample = get_voice_sample_path(username) if username else None
    audio_out = synthesize(translated_text, language=to_lang, voice_sample_path=voice_sample)

    return Response(
        content=audio_out,
        media_type="audio/wav",
        headers={
            "X-Original-Text": original_text,
            "X-Translated-Text": translated_text,
        }
    )


# ──────────────────────────────────────────────
# Voice clone upload
# ──────────────────────────────────────────────

@app.post("/voice/upload")
async def upload_voice_sample(
    audio: UploadFile = File(...),
    username: str = Form(...),
):
    """
    Save a user's voice sample for cloning.
    Expects a WAV file, stores it as models/voices/{username}.wav
    """
    os.makedirs("models/voices", exist_ok=True)
    save_path = f"models/voices/{username}.wav"

    with open(save_path, "wb") as f:
        f.write(await audio.read())

    return {"status": "saved", "path": save_path}


@app.get("/voice/status/{username}")
async def voice_status(username: str):
    """Check if a user has a voice sample uploaded."""
    path = get_voice_sample_path(username)
    return {"has_voice_clone": path is not None}
