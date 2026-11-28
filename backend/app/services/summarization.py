
import os
import json
import requests
from openai import OpenAI


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2"


def generate_meeting_summary(transcript: str):

    prompt = f"""
You are an intelligent AI meeting assistant.

Analyze this meeting transcript.

Return ONLY valid JSON using this structure:

{{
    "meeting_summary": "Short meeting summary",
    "key_points": ["Point 1", "Point 2"],
    "decisions": ["Decision 1"],
    "action_items": [
        {{
            "task": "Task description",
            "owner": "Person responsible or null",
            "deadline": "Deadline or null"
        }}
    ]
}}

Rules:
- Never invent information.
- Only include genuine tasks that require someone to act.
- Do not treat general statements as action items.
- Only include owners and deadlines explicitly mentioned.
- Use empty arrays when no items exist.
- Return valid JSON only.

Transcript:
{transcript}
"""

    groq_api_key = os.getenv("GROQ_API_KEY")

    # Production: use Groq
    if groq_api_key:
        client = OpenAI(
            api_key=groq_api_key,
            base_url="https://api.groq.com/openai/v1"
        )

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.2,
            response_format={"type": "json_object"}
        )

        result = response.choices[0].message.content
        data = json.loads(result)

    # Local development: use Ollama
    else:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            },
            timeout=300
        )

        response.raise_for_status()

        result = response.json()
        data = json.loads(result["response"])

    return {
        "meeting_summary": data.get("meeting_summary", ""),
        "key_points": data.get("key_points", []),
        "decisions": data.get("decisions", []),
        "action_items": data.get("action_items", [])
    }


def format_meeting_summary(data):

    summary = data.get("meeting_summary", "")
    key_points = data.get("key_points", [])
    decisions = data.get("decisions", [])
    action_items = data.get("action_items", [])

    output = f"## Meeting Summary\n\n{summary}\n\n"
    output += "## Key Points\n\n"

    output += "".join(
        f"- {point}\n" for point in key_points
    ) or "- None identified\n"

    output += "\n## Decisions Made\n\n"

    output += "".join(
        f"- {decision}\n" for decision in decisions
    ) or "- None mentioned in transcript\n"

    output += "\n## Action Items\n\n"

    if action_items:
        for item in action_items:
            task = item.get("task", "Task not specified")
            owner = item.get("owner")
            deadline = item.get("deadline")

            line = f"- {task}"

            if owner:
                line += f" (Owner: {owner})"

            if deadline:
                line += f" (Deadline: {deadline})"

            output += line + "\n"
    else:
        output += "- None mentioned in transcript\n"

    return output
