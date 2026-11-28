
import os
from openai import OpenAI


def transcribe_audio(file_path: str):

    groq_api_key = os.getenv("GROQ_API_KEY")

    # Hosted transcription when Groq is configured
    if groq_api_key:
        client = OpenAI(
            api_key=groq_api_key,
            base_url="https://api.groq.com/openai/v1"
        )

        with open(file_path, "rb") as audio_file:
            result = client.audio.transcriptions.create(
                file=audio_file,
                model="whisper-large-v3-turbo",
                response_format="verbose_json"
            )

        return {
            "transcription": result.text.strip(),
            "language": getattr(result, "language", None),
            "language_probability": None
        }

    # Local development: load Faster-Whisper only when needed
    from faster_whisper import WhisperModel

    model = WhisperModel(
        "base",
        device="cpu",
        compute_type="int8"
    )

    segments, info = model.transcribe(file_path)

    transcription = " ".join(
        segment.text.strip() for segment in segments
    ).strip()

    return {
        "transcription": transcription,
        "language": info.language,
        "language_probability": info.language_probability
    }
