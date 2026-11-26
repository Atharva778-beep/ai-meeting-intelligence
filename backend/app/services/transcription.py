from faster_whisper import WhisperModel


# Load the model
model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)


def transcribe_audio(file_path: str):

    segments, info = model.transcribe(file_path)

    transcription = ""

    for segment in segments:
        transcription += segment.text + " "

    return {
        "transcription": transcription.strip(),
        "language": info.language,
        "language_probability": info.language_probability
    }