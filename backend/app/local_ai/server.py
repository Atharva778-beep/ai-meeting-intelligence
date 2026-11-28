
import os
import secrets
import tempfile

import requests
from fastapi import FastAPI, File, UploadFile, HTTPException, Header
from faster_whisper import WhisperModel

app = FastAPI(title="Local Meeting AI Service")

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:latest"

# Private key must be configured before the service starts
LOCAL_AI_API_KEY = os.getenv("LOCAL_AI_API_KEY")

if not LOCAL_AI_API_KEY:
    raise RuntimeError("LOCAL_AI_API_KEY environment variable is missing")


# Load transcription model once at startup
whisper_model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)


@app.get("/health")
def health():
    return {"status": "Local AI service is running"}


@app.post("/process-audio")
async def process_audio(
    file: UploadFile = File(...),
    x_local_ai_key: str = Header(...)
):
    # Verify the caller's private key
    if not secrets.compare_digest(
        x_local_ai_key,
        LOCAL_AI_API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication key"
        )

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    suffix = os.path.splitext(file.filename)[1] or ".wav"
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:
            temp_path = temp_file.name
            content = await file.read()
            temp_file.write(content)

        segments, info = whisper_model.transcribe(temp_path)

        transcript = " ".join(
            segment.text.strip() for segment in segments
        ).strip()

        if not transcript:
            raise HTTPException(
                status_code=422,
                detail="No speech detected in the audio"
            )

        prompt = f"""
Analyze this meeting transcript:

{transcript}

Return a JSON object with these fields:
- summary: a concise meeting summary
- key_points: an array of important points
- decisions: an array of decisions
- action_items: an array of objects containing task, owner, and deadline.

Return valid JSON only.
"""

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            },
            timeout=300
        )
        response.raise_for_status()

        return {
            "transcription": transcript,
            "language": info.language,
            "ai_result": response.json()["response"]
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Local AI processing failed"
        )
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
