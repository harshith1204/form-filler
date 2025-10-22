from __future__ import annotations

import json
import os
from typing import Any, Dict, List
import re

from groq import Groq
from dotenv import load_dotenv
load_dotenv()

SYSTEM_JSON_EXTRACTOR = (
    "You are a specialized information extraction assistant for jewellery savings schemes and financial plans. "
    "Your task is to carefully analyze OCR-extracted text from savings plan documents and extract structured information. "
    "\n\nKey Guidelines:\n"
    "1. Extract information exactly as it appears in the text\n"
    "2. For numerical values, extract only the number (remove currency symbols, commas)\n"
    "3. For durations, extract the number of months as an integer\n"
    "4. For text fields, preserve the original wording and tone\n"
    "5. If a field is not mentioned in the text, use null\n"
    "6. For enum fields, match to the closest valid option\n"
    "7. For arrays, extract all mentioned items\n"
    "8. Be thorough - check the entire document for scattered information\n"
    "\nReturn ONLY valid JSON matching the provided schema. No commentary."
)


class GroqJSONClient:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY not set")
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        self._client = Groq(api_key=self.api_key)

    def _build_monetary_context_windows(self, ocr_text: str, max_windows: int = 12) -> str:
        """Extract small context windows around monetary keywords to disambiguate values.

        We look for lines containing installment or enrollment keywords and include
        the previous/next lines to provide local context to the LLM.
        """
        if not ocr_text:
            return ""

        lines = [ln.strip() for ln in ocr_text.splitlines()]
        windows: List[str] = []
        seen: set[str] = set()

        inst_kw = [
            "installment", "instalment", "per month", "monthly", "every month",
            "denomination", "option", "plan amount", "scheme amount"
        ]
        enroll_kw = [
            "enrollment", "enrolment", "registration", "joining",
            "admin fee", "processing", "membership"
        ]

        def contains_kw(text: str, keywords: List[str]) -> bool:
            t = text.lower()
            return any(k in t for k in keywords)

        for idx, line in enumerate(lines):
            if contains_kw(line, inst_kw) or contains_kw(line, enroll_kw):
                start = max(0, idx - 1)
                end = min(len(lines), idx + 2)
                snippet = " \n".join([ln for ln in lines[start:end] if ln])
                if snippet and snippet not in seen:
                    windows.append(snippet)
                    seen.add(snippet)
                    if len(windows) >= max_windows:
                        break

        # Fallback: include lines that have currency and per month
        if not windows:
            money_re = re.compile(r"(₹|rs\.?|inr)\s*\d", re.IGNORECASE)
            for idx, line in enumerate(lines):
                if money_re.search(line) and ("month" in line.lower() or "install" in line.lower()):
                    start = max(0, idx - 1)
                    end = min(len(lines), idx + 2)
                    snippet = " \n".join([ln for ln in lines[start:end] if ln])
                    if snippet and snippet not in seen:
                        windows.append(snippet)
                        seen.add(snippet)
                        if len(windows) >= max_windows:
                            break

        if not windows:
            return ""
        header = (
            "The following snippets are local contexts likely containing monetary fields. "
            "Prefer values in these snippets for minimum_installment, maximum_installment, and enrollment_fee:"
        )
        return header + "\n\n- " + "\n- ".join(windows)

    def extract_json(
        self, 
        ocr_text: str, 
        json_schema: Dict[str, Any],
        custom_instructions: str | None = None
    ) -> Dict[str, Any]:
        """Extract structured JSON from OCR text using the provided schema.
        
        Args:
            ocr_text: The OCR-extracted text to analyze
            json_schema: JSON schema defining the expected output structure
            custom_instructions: Optional additional instructions for extraction
        
        Returns:
            Extracted data as a dictionary matching the schema
        """
        schema_str = json.dumps(json_schema, indent=2)
        
        user_prompt = (
            "Extract the structured data from the following savings scheme document.\n\n"
            f"JSON Schema:\n{schema_str}\n\n"
        )
        
        if custom_instructions:
            user_prompt += f"Additional Instructions:\n{custom_instructions}\n\n"
        
        user_prompt += (
            "Field Extraction Tips:\n"
            "- scheme_name: Look for official plan name, often in headers or titles\n"
            "- duration_months: Extract number from phrases like '12 months', '11+1 months'\n"
            "- plan_type: Identify if it's 'Amount Plan', 'Gold Protection', or 'Installment'\n"
            "- min/max installment: Choose values near 'installment', 'per month', 'monthly'; use options list if provided\n"
            "- enrollment_fee: Choose values near 'enrollment/registration/joining/admin'; map 'free' to 0\n"
            "- eligible_products: Look for mentions of Gold, Diamond, Silver\n"
            "- rules/procedures: Extract complete paragraphs explaining terms\n\n"
        )

        # Add targeted context windows for monetary fields
        monetary_context = self._build_monetary_context_windows(ocr_text)
        if monetary_context:
            user_prompt += monetary_context + "\n\n"

        user_prompt += (
            f"Full OCR Text (for reference if needed):\n{ocr_text}\n\n"
            "Return ONLY the JSON object with extracted data."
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
    
    def extract_with_confidence(
        self,
        ocr_text: str,
        json_schema: Dict[str, Any],
        custom_instructions: str | None = None
    ) -> Dict[str, Any]:
        """Extract JSON with confidence scoring for each field.
        
        Returns a dict with 'data' and 'confidence' keys.
        """
        # First pass: extract data normally
        data = self.extract_json(ocr_text, json_schema, custom_instructions)
        
        # Second pass: ask for confidence scores
        confidence_prompt = (
            "Based on the OCR text provided earlier, rate your confidence (0.0 to 1.0) "
            "for each extracted field. Consider text quality, clarity, and completeness.\n\n"
            "Return JSON with field names as keys and confidence scores as values."
        )
        
        confidence_completion = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a confidence estimator for extracted data."},
                {"role": "user", "content": confidence_prompt},
            ],
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        
        confidence_content = confidence_completion.choices[0].message.content
        confidence_scores = json.loads(confidence_content)
        
        return {
            "data": data,
            "confidence": confidence_scores
        }

