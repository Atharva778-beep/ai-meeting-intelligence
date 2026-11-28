
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.meetings import router as meetings_router
from app.database import engine, Base
from app import models


app = FastAPI(
    title="AI Meeting Intelligence API",
    description="Backend for our AI Meeting Intelligence Platform",
    version="1.0.0"
)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    allowed_origins.append(frontend_url.rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables automatically
Base.metadata.create_all(bind=engine)


@app.get("/")
def home():
    return {
        "message": "AI Meeting Intelligence API is running!",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(
    meetings_router,
    prefix="/meetings",
    tags=["Meetings"]
)
