import requests
import json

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