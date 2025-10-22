from __future__ import annotations

from typing import Any, Dict, Optional, List
import re

# Enhanced JSON Schema with descriptions and validation rules
SAVINGS_SCHEME_SCHEMA = {
    "type": "object",
    "properties": {
        "scheme_name": {
            "type": "string",
            "description": "The official name of the savings plan (e.g., 'Golden Future Jewellery Plan')",
            "minLength": 3,
        },
        "short_name": {
            "type": "string",
            "description": "A shorter, easy-to-use version of the scheme name (e.g., 'Gold Savings Plan')",
        },
        "business_name": {
            "type": "string",
            "description": "The registered name of the jewellery business (e.g., 'XYZ Jewellers Pvt. Ltd.')",
        },
        "store_name": {
            "type": "string",
            "description": "The branch/store where the plan is offered (e.g., 'XYZ Jewellers - Main Branch')",
        },
        "duration_months": {
            "type": ["integer", "null"],
            "description": "Total length of the scheme in months (e.g., 12 for a 12-month plan)",
            "minimum": 1,
            "maximum": 120,
        },
        "plan_type": {
            "type": "string",
            "enum": ["Amount Plan", "Gold Protection", "Installment", "Other"],
            "description": (
                "Type of savings plan: "
                "'Amount Plan' = pay for set months, get benefit in last month; "
                "'Gold Protection' = pay equated advances with benefits in VA/making charges; "
                "'Installment' = regular installment-based plan"
            ),
        },
        "minimum_installment": {
            "type": ["number", "null"],
            "description": "Lowest monthly installment amount in rupees (e.g., 1000 for ₹1,000)",
            "minimum": 0,
        },
        "maximum_installment": {
            "type": ["number", "null"],
            "description": "Highest monthly installment amount in rupees (e.g., 25000 for ₹25,000)",
            "minimum": 0,
        },
        "enrollment_fee": {
            "type": ["number", "null"],
            "description": "One-time joining/registration fee in rupees (0 if free, null if not mentioned)",
            "minimum": 0,
        },
        "minimum_redemption_month": {
            "type": ["integer", "null"],
            "description": "Earliest month from which redemption is allowed (e.g., 11 in a 12-month plan)",
            "minimum": 1,
        },
        "installment_gap": {
            "type": ["integer", "null"],
            "description": "Payment frequency in months (1 = monthly, 2 = bi-monthly, etc.)",
            "minimum": 1,
            "default": 1,
        },
        "suggested_values": {
            "type": "string",
            "description": (
                "Comma-separated list of predefined installment amounts "
                "(e.g., '1000, 2000, 5000, 10000')"
            ),
        },
        "eligible_products": {
            "type": "array",
            "items": {
                "type": "string",
                "enum": ["Gold", "Diamond", "Silver", "Platinum", "Other"],
            },
            "description": "Types of jewellery covered under the scheme (can be multiple)",
        },
        "description": {
            "type": "string",
            "description": (
                "Short marketing description (1-2 lines) highlighting the plan's key benefit "
                "(e.g., 'Save monthly, get an extra month's benefit on jewellery purchases')"
            ),
            "maxLength": 500,
        },
        "about_the_plan": {
            "type": "string",
            "description": (
                "Detailed explanation of the plan in customer-friendly language, "
                "including how it works, benefits, and timeline"
            ),
        },
        "early_redemption_rules": {
            "type": "string",
            "description": (
                "Conditions and penalties for withdrawing before maturity "
                "(e.g., 'No benefits if withdrawn before 6 months')"
            ),
        },
        "foreclosure_rules": {
            "type": "string",
            "description": (
                "What happens if customer discontinues midway "
                "(e.g., 'Only principal refunded, all benefits forfeited')"
            ),
        },
        "jeweller_benefit_structure": {
            "type": "string",
            "description": (
                "How the jeweller benefits from the scheme "
                "(e.g., 'Steady cash inflow, customer loyalty, festive sales')"
            ),
        },
        "how_does_scheme_work": {
            "type": "string",
            "description": (
                "Step-by-step process explaining how customers enroll, pay, "
                "and redeem (numbered or bulleted points preferred)"
            ),
        },
        "how_to_redeem": {
            "type": "string",
            "description": (
                "Instructions for customers at maturity on how to use their savings "
                "(e.g., 'Visit store with ID, select jewellery, pay difference if any')"
            ),
        },
    },
    "required": ["scheme_name"],  # Only scheme_name is truly required
}


# Field categories for better prompting
FIELD_CATEGORIES = {
    "basic_info": [
        "scheme_name",
        "short_name",
        "business_name",
        "store_name",
    ],
    "financial_details": [
        "duration_months",
        "plan_type",
        "minimum_installment",
        "maximum_installment",
        "enrollment_fee",
        "suggested_values",
    ],
    "configuration": [
        "minimum_redemption_month",
        "installment_gap",
        "eligible_products",
    ],
    "descriptions": [
        "description",
        "about_the_plan",
    ],
    "rules_and_procedures": [
        "early_redemption_rules",
        "foreclosure_rules",
        "jeweller_benefit_structure",
        "how_does_scheme_work",
        "how_to_redeem",
    ],
}


def get_extraction_instructions() -> str:
    """Get detailed extraction instructions for the LLM."""
    return """
EXTRACTION GUIDELINES BY FIELD TYPE:

1. BASIC INFORMATION
   - scheme_name: Look in headers, titles, bold text. Should be unique and official.
   - short_name: Often appears as abbreviated version or alternate name.
   - business_name: Full legal business name (look for Pvt. Ltd., LLC, etc.)
   - store_name: Branch or outlet name (may be same as business name)

2. FINANCIAL DETAILS
   - duration_months: Extract ONLY the number (12 from "12 months", "11+1", etc.)
   - plan_type: Match to: Amount Plan, Gold Protection, or Installment
   - minimum/maximum_installment:
     - Use ONLY amounts clearly tied to recurring payments (e.g., "per month", "monthly installment", "instalment", "every month")
     - Prefer values near words like: minimum, maximum, starting at, upto, up to, options, denominations
     - If the document lists installment options (e.g., 1000, 2000, 5000), set minimum_installment to the smallest option and maximum_installment to the largest
     - IGNORE totals, maturity amounts, discounts, gifts, gold weight/rate, making/VA charges, and 11+1 month style expressions
     - Extract numeric value only, remove ₹, Rs., INR, commas
   - enrollment_fee:
     - One-time joining/registration/enrolment/admin/processing/membership fee
     - Treat phrases like "no registration fee", "free enrollment", "zero enrollment" as 0
     - Use null if not mentioned; do NOT infer from other fees (e.g., making/VA charges)
   - suggested_values: Common preset amounts (format as: "1000, 2000, 5000")

3. CONFIGURATION
   - minimum_redemption_month: When can customer first redeem? (e.g., after month 11)
   - installment_gap: How often to pay? 1=monthly, 2=bi-monthly, 3=quarterly
   - eligible_products: Extract array of mentioned types: ["Gold", "Diamond", "Silver"]

4. DESCRIPTIONS & EXPLANATIONS
   - description: 1-2 sentence tagline/summary
   - about_the_plan: Full detailed explanation, keep original wording

5. RULES & PROCEDURES
   - early_redemption_rules: What happens if redeemed early?
   - foreclosure_rules: What happens if discontinued?
   - jeweller_benefit_structure: How does jeweller benefit?
   - how_does_scheme_work: Step-by-step process (preserve numbering)
   - how_to_redeem: Redemption instructions

EXTRACTION TIPS:
- Check ENTIRE document - information may be scattered
- Preserve original tone and wording for text fields
- For calculations/formulas, include the full expression
- If text mentions "11+1 months", duration = 12
- Benefits are usually described in last month terms
- Look for tables, bullet points, and numbered lists

CONTEXT PRIORITIZATION FOR MONETARY FIELDS:
- When multiple numbers are present, choose values that co-occur with installment keywords within the same line or adjacent line
- For minimum/maximum_installment, prefer numbers in the same list/table/line as "installment" or "per month"
- For enrollment_fee, prefer numbers near: enrollment, registration, joining, admin, processing, membership; map "free" to 0
"""


def _parse_numeric_list(text: str) -> List[float]:
    pattern = re.compile(r"\d[\d,]*\.?\d*")
    values: List[float] = []
    for match in pattern.findall(text or ""):
        num = match.replace(",", "")
        try:
            values.append(float(num))
        except ValueError:
            continue
    return values


def _value_near_keywords(value: float, text: str, keywords: List[str]) -> bool:
    if not text:
        return False
    value_int = int(round(value))
    plain = str(value_int)
    with_commas = f"{value_int:,}"
    pattern = re.compile(rf"(.{{0,80}})({re.escape(plain)}|{re.escape(with_commas)})(.{{0,80}})", re.IGNORECASE)
    for m in pattern.finditer(text):
        window = (m.group(1) + m.group(2) + m.group(3)).lower()
        if any(k in window for k in keywords):
            return True
    return False


def validate_extracted_data(data: Dict[str, Any], ocr_text: Optional[str] = None) -> Dict[str, Any]:
    """Validate and post-process extracted data.
    
    Args:
        data: Raw extracted data from LLM
        ocr_text: Full OCR text for context-aware validation and normalization
        
    Returns:
        Validated and cleaned data with warnings/errors if any
    """
    warnings = []
    errors = []
    
    # Required field check
    if not data.get("scheme_name"):
        errors.append("scheme_name is required but missing")
    
    # Logical validations
    if data.get("minimum_installment") and data.get("maximum_installment"):
        if data["minimum_installment"] > data["maximum_installment"]:
            warnings.append(
                f"minimum_installment ({data['minimum_installment']}) > "
                f"maximum_installment ({data['maximum_installment']})"
            )
    
    if data.get("minimum_redemption_month") and data.get("duration_months"):
        if data["minimum_redemption_month"] > data["duration_months"]:
            warnings.append(
                f"minimum_redemption_month ({data['minimum_redemption_month']}) > "
                f"duration_months ({data['duration_months']})"
            )
    
    # Clean and normalize data
    cleaned = data.copy()
    
    # Normalize plan_type
    if cleaned.get("plan_type"):
        plan_type_lower = cleaned["plan_type"].lower()
        if "amount" in plan_type_lower:
            cleaned["plan_type"] = "Amount Plan"
        elif "gold protection" in plan_type_lower or "protection" in plan_type_lower:
            cleaned["plan_type"] = "Gold Protection"
        elif "installment" in plan_type_lower:
            cleaned["plan_type"] = "Installment"
    
    # Ensure eligible_products is a list
    if isinstance(cleaned.get("eligible_products"), str):
        # Convert comma-separated string to list
        cleaned["eligible_products"] = [
            p.strip().capitalize() 
            for p in cleaned["eligible_products"].split(",")
        ]
    
    # Clean suggested_values (remove currency symbols)
    if cleaned.get("suggested_values"):
        suggested = cleaned["suggested_values"]
        suggested = suggested.replace("₹", "").replace("Rs.", "").replace("Rs", "")
        cleaned["suggested_values"] = suggested.strip()
        # If min/max are missing, derive from suggested values
        if cleaned.get("minimum_installment") in (None, 0) or cleaned.get("maximum_installment") in (None, 0):
            nums = _parse_numeric_list(suggested)
            if nums:
                if cleaned.get("minimum_installment") in (None, 0):
                    cleaned["minimum_installment"] = float(min(nums))
                if cleaned.get("maximum_installment") in (None, 0):
                    cleaned["maximum_installment"] = float(max(nums))

    # Enrollment fee normalization from OCR context
    if cleaned.get("enrollment_fee") is None and ocr_text:
        text_lower = ocr_text.lower()
        if any(phrase in text_lower for phrase in [
            "no registration fee",
            "no enrolment fee",
            "no enrollment fee",
            "free enrollment",
            "free enrolment",
            "zero enrollment",
            "zero enrolment",
            "no joining fee",
        ]):
            cleaned["enrollment_fee"] = 0.0

    # Context-aware sanity checks for monetary fields
    if ocr_text:
        installment_keywords = [
            "installment", "instalment", "per month", "monthly", "every month", "denomination", "option"
        ]
        enrollment_keywords = [
            "enrollment", "enrolment", "registration", "joining", "admin fee", "processing", "membership"
        ]

        if isinstance(cleaned.get("minimum_installment"), (int, float)):
            if not _value_near_keywords(float(cleaned["minimum_installment"]), ocr_text, installment_keywords):
                warnings.append(
                    "minimum_installment not found near installment keywords in OCR text; please verify"
                )

        if isinstance(cleaned.get("maximum_installment"), (int, float)):
            if not _value_near_keywords(float(cleaned["maximum_installment"]), ocr_text, installment_keywords):
                warnings.append(
                    "maximum_installment not found near installment keywords in OCR text; please verify"
                )

        if isinstance(cleaned.get("enrollment_fee"), (int, float)) and cleaned.get("enrollment_fee") not in (None, 0):
            if not _value_near_keywords(float(cleaned["enrollment_fee"]), ocr_text, enrollment_keywords):
                warnings.append(
                    "enrollment_fee not found near enrollment/registration keywords in OCR text; please verify"
                )
    
    return {
        "data": cleaned,
        "warnings": warnings,
        "errors": errors,
        "is_valid": len(errors) == 0,
    }

