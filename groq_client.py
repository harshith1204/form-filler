from __future__ import annotations

import json
import os
from typing import Any, Dict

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
            "- min/max installment: Prefer amounts tied to 'installment/instalment', 'monthly', 'advance', 'subscription', or 'EMI'; handle ranges like '₹1,000 to ₹5,000'; if only one monthly installment amount appears, set both min and max to it; remove ₹/Rs./INR and commas\n"
            "- enrollment fee: Detect 'enrol(l)ment/joining/registration/admission/processing fee'; if 'free/waived/zero' then 0; if absent then null; do not confuse with making/VA charges or last-month benefits\n"
            "- eligible_products: Look for mentions of Gold, Diamond, Silver\n"
            "- rules/procedures: Extract complete paragraphs explaining terms\n\n"
            f"OCR Text:\n{ocr_text}\n\n"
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

