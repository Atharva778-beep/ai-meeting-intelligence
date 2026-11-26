from sqlalchemy import (
    Column, Integer, String, Text, Float,
    DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)

    original_filename = Column(String, nullable=False)
    saved_filename = Column(String, nullable=False)

    file_size_bytes = Column(Integer)

    transcription = Column(Text, nullable=False)
    ai_summary = Column(Text, nullable=False)

    detected_language = Column(String)
    language_probability = Column(Float)

    created_at = Column(DateTime, default=datetime.utcnow)

    action_items = relationship(
        "ActionItem",
        back_populates="meeting",
        cascade="all, delete-orphan"
    )


class ActionItem(Base):
    __tablename__ = "action_items"

    id = Column(Integer, primary_key=True, index=True)

    meeting_id = Column(
        Integer,
        ForeignKey("meetings.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    task = Column(Text, nullable=False)
    owner = Column(String, nullable=True)
    deadline = Column(String, nullable=True)

    status = Column(String, default="pending", nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    meeting = relationship(
        "Meeting",
        back_populates="action_items"
    )