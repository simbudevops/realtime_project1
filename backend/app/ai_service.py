import json, os
import httpx
from .schemas import AIPreview

SYSTEM_PROMPT = '''
You are a careful assistant for a parent's child activity tracker.
Convert the user's instruction into ONE JSON object with keys:
action (create|update|delete), record_id (integer or null),
category (string or null), title (string or null), details (string or null),
explanation (short string).
For updates/deletes, use an existing record ID from the supplied records.
If the user refers to a record by name, match its title/category and use its ID.
For create, provide category, title and details.
For update, provide only changed values plus record_id; do not invent missing values.
If ambiguous or unsupported, return action "invalid" and explain what is missing.
Never claim that a change has been saved. This endpoint only creates a preview.
Return JSON only.
'''

async def build_preview(instruction: str, records: list[dict]) -> AIPreview:
    url = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/chat"
    model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
    prompt = (
        f"Existing records:\n{json.dumps(records, ensure_ascii=False)}\n\n"
        f"User instruction:\n{instruction}"
    )
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(url, json={
            "model": model,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ]
        })
        response.raise_for_status()
        payload = response.json()
    content = payload.get("message", {}).get("content", "{}")
    data = json.loads(content)
    return AIPreview.model_validate(data)


CHAT_PROMPT = "You are Raegan AI, a warm, friendly assistant for Raegan's Magical World (a child activity tracker). Reply warmly to greetings, give fun activity ideas, and help parents brainstorm memories. Keep replies concise and cheerful."

async def build_chat(message: str, records: list[dict]) -> str:
    url = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/chat"
    model = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
    prompt = f"Saved memories:\n{json.dumps(records, ensure_ascii=False)}\n\nUser:\n{message}"
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(url, json={
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": CHAT_PROMPT},
                {"role": "user", "content": prompt}
            ]
        })
        response.raise_for_status()
        payload = response.json()
    return payload.get("message", {}).get("content", "Welcome!! How can I help you? ✨").strip()
