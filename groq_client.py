from __future__ import annotations

import json
import os
from typing import Any, Dict

from groq import Groq
from dotenv import load_dotenv
load_dotenv()

SYSTEM_JSON_EXTRACTOR = (
    "You are a meticulous information extraction assistant. "
    "Given OCR text and a JSON schema, return only valid JSON matching the schema. "
    "Do not include commentary. If a field is missing, use null."
)


class GroqJSONClient:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY not set")
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        self._client = Groq(api_key=self.api_key)

    def extract_json(self, ocr_text: str, json_schema: Dict[str, Any]) -> Dict[str, Any]:
        schema_str = json.dumps(json_schema)
        user_prompt = (
            "Extract the structured data from the following OCR text.\n\n"
            f"JSON Schema: {schema_str}\n\n"
            f"OCR Text:\n{ocr_text}\n\n"
            "Return ONLY JSON."
        )
        completion = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_JSON_EXTRACTOR},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        content = completion.choices[0].message.content
        return json.loads(content)

