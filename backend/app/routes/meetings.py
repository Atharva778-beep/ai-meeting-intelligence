
import os
import json
import uuid
import requests

from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.transcription import transcribe_audio
from app.services.summarization import (
    generate_meeting_summary,
    format_meeting_summary
)
from app.database import SessionLocal
from app.models import Meeting, ActionItem


router = APIRouter()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".mp3", ".wav", ".m4a", ".mp4", ".mpeg", ".webm"
}


def serialize_action_item(item):
    return {
        "id": item.id,
        "meeting_id": item.meeting_id,
        "task": item.task,
        "owner": item.owner,
        "deadline": item.deadline,
        "status": item.status,
        "created_at": item.created_at
    }


# Upload and process meeting audio
@router.post("/upload")
async def upload_meeting_audio(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(400, "No filename provided")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Unsupported audio format")

    unique_filename = f"{uuid.uuid4()}{extension}"
    file_path = UPLOAD_DIR / unique_filename

    content = await file.read()

    with open(file_path, "wb") as f:
        f.write(content)

    db = SessionLocal()

    try:
        local_ai_url = os.getenv("LOCAL_AI_SERVICE_URL")
        local_ai_key = os.getenv("LOCAL_AI_API_KEY")

        if local_ai_url:

            if not local_ai_key:
                raise HTTPException(
                    status_code=500,
                    detail="Local AI authentication is not configured"
                )

            # Send audio to the authenticated local AI service
            with open(file_path, "rb") as audio_file:

                response = requests.post(
                    f"{local_ai_url.rstrip('/')}/process-audio",
                    headers={
                        "x-local-ai-key": local_ai_key
                    },
                    files={
                        "file": (
                            file.filename,
                            audio_file,
                            file.content_type or "application/octet-stream"
                        )
                    },
                    timeout=600
                )

            response.raise_for_status()

            ai_response = response.json()

            transcript = ai_response["transcription"]

            intelligence = json.loads(
                ai_response["ai_result"]
            )

            language = ai_response.get("language")
            language_probability = None

        else:
            # Local development: use existing local AI workflow
            transcription_result = transcribe_audio(
                str(file_path)
            )

            transcript = transcription_result["transcription"]

            intelligence = generate_meeting_summary(
                transcript
            )

            language = transcription_result["language"]

            language_probability = transcription_result[
                "language_probability"
            ]

        # Format meeting summary
        summary = format_meeting_summary(intelligence)

        # Save meeting in database
        meeting = Meeting(
            original_filename=file.filename,
            saved_filename=unique_filename,
            file_size_bytes=len(content),
            transcription=transcript,
            ai_summary=summary,
            detected_language=language,
            language_probability=language_probability
        )

        db.add(meeting)
        db.flush()

        # Save extracted action items
        saved_items = []

        for item in intelligence.get("action_items", []):

            task = str(item.get("task") or "").strip()

            if not task:
                continue

            action = ActionItem(
                meeting_id=meeting.id,
                task=task,
                owner=item.get("owner"),
                deadline=item.get("deadline"),
                status="pending"
            )

            db.add(action)
            saved_items.append(action)

        db.commit()
        db.refresh(meeting)

        return {
            "message": "Meeting processed successfully",
            "meeting_id": meeting.id,
            "original_filename": file.filename,
            "transcription": transcript,
            "ai_summary": summary,
            "action_items": [
                serialize_action_item(item)
                for item in saved_items
            ],
            "status": "success"
        }

    except HTTPException:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    except Exception as e:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Meeting processing failed: {str(e)}"
        )

    finally:
        db.close()


# Get all meetings
@router.get("/")
def get_all_meetings():

    db = SessionLocal()

    try:
        meetings = db.query(Meeting).order_by(
            Meeting.created_at.desc()
        ).all()

        return {
            "total_meetings": len(meetings),
            "meetings": [
                {
                    "id": m.id,
                    "original_filename": m.original_filename,
                    "saved_filename": m.saved_filename,
                    "file_size_bytes": m.file_size_bytes,
                    "transcription": m.transcription,
                    "ai_summary": m.ai_summary,
                    "detected_language": m.detected_language,
                    "language_probability": m.language_probability,
                    "created_at": m.created_at
                }
                for m in meetings
            ]
        }

    finally:
        db.close()


# Get action item statistics
@router.get("/action-items/stats")
def get_action_item_stats():

    db = SessionLocal()

    try:
        total = db.query(ActionItem).count()

        completed = db.query(ActionItem).filter(
            ActionItem.status == "completed"
        ).count()

        return {
            "total": total,
            "completed": completed,
            "pending": total - completed
        }

    finally:
        db.close()


# Search meetings
@router.get("/search")
def search_meetings(keyword: str):

    db = SessionLocal()

    try:
        meetings = db.query(Meeting).filter(
            Meeting.transcription.contains(keyword) |
            Meeting.ai_summary.contains(keyword)
        ).order_by(Meeting.created_at.desc()).all()

        return {
            "keyword": keyword,
            "total_results": len(meetings),
            "meetings": [
                {
                    "id": m.id,
                    "original_filename": m.original_filename,
                    "transcription": m.transcription,
                    "ai_summary": m.ai_summary,
                    "created_at": m.created_at
                }
                for m in meetings
            ]
        }

    finally:
        db.close()


# Get meeting by ID
@router.get("/{meeting_id}")
def get_meeting_by_id(meeting_id: int):

    db = SessionLocal()

    try:
        meeting = db.query(Meeting).filter(
            Meeting.id == meeting_id
        ).first()

        if not meeting:
            raise HTTPException(404, "Meeting not found")

        return {
            "id": meeting.id,
            "original_filename": meeting.original_filename,
            "saved_filename": meeting.saved_filename,
            "file_size_bytes": meeting.file_size_bytes,
            "transcription": meeting.transcription,
            "ai_summary": meeting.ai_summary,
            "detected_language": meeting.detected_language,
            "language_probability": meeting.language_probability,
            "created_at": meeting.created_at,
            "action_items": [
                serialize_action_item(item)
                for item in meeting.action_items
            ]
        }

    finally:
        db.close()


# Update action item status
@router.patch("/action-items/{action_item_id}")
def update_action_item(action_item_id: int, payload: dict):

    db = SessionLocal()

    try:
        item = db.query(ActionItem).filter(
            ActionItem.id == action_item_id
        ).first()

        if not item:
            raise HTTPException(404, "Action item not found")

        status = payload.get("status")

        if status not in ["pending", "completed"]:
            raise HTTPException(
                400,
                "Status must be pending or completed"
            )

        item.status = status

        db.commit()
        db.refresh(item)

        return serialize_action_item(item)

    finally:
        db.close()


# Delete meeting
@router.delete("/{meeting_id}")
def delete_meeting(meeting_id: int):

    db = SessionLocal()

    try:
        meeting = db.query(Meeting).filter(
            Meeting.id == meeting_id
        ).first()

        if not meeting:
            raise HTTPException(404, "Meeting not found")

        saved_filename = meeting.saved_filename

        db.delete(meeting)
        db.commit()

        file_path = UPLOAD_DIR / saved_filename

        if file_path.exists():
            file_path.unlink()

        return {
            "message": "Meeting and associated action items deleted",
            "meeting_id": meeting_id,
            "status": "success"
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()
