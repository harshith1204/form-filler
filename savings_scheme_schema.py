from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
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
       • Look for words: "installment"/"instalment", "monthly", "advance", "subscription", "EMI"
       • Prefer amounts with currency markers (₹, Rs., INR)
       • If a range is given (e.g., "₹1,000 to ₹5,000" or "from ₹1,000 up to ₹5,000"), set min/max accordingly
       • If only one amount is given for monthly installment, set both min and max to that value (fixed installment)
       • Remove currency symbols and commas; return numbers only
   - enrollment_fee:
       • Synonyms: "enrollment/enrolment fee", "joining fee", "registration fee", "admission fee", "processing charges"
       • If explicitly "no/zero/free/waived" → use 0
       • If a one-time amount is mentioned with those terms → extract the numeric value
       • If not mentioned at all → use null (do NOT confuse with making/VA charges or last-month benefits)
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
- Do not confuse discounts/benefits or making/VA charges with enrollment fee
"""


def _to_number(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        trimmed = value.strip()
        if not trimmed:
            return None
        # Remove currency markers and common clutter
        cleaned = re.sub(r"[₹,]", "", trimmed, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b(?:rs\.?|inr|/-)\b", "", cleaned, flags=re.IGNORECASE)
        cleaned = cleaned.strip()
        try:
            return float(cleaned)
        except ValueError:
            # Try to extract first numeric sequence
            m = re.search(r"\d+(?:\.\d+)?", cleaned)
            if m:
                try:
                    return float(m.group(0))
                except ValueError:
                    return None
    return None


def _parse_numbers_from_csv(text: str) -> List[float]:
    if not text:
        return []
    nums: List[float] = []
    for part in re.split(r"[;,\s]+", text):
        num = _to_number(part)
        if num is not None:
            nums.append(num)
    return nums


def _extract_range_amounts(text: str) -> Optional[Tuple[float, float]]:
    if not text:
        return None
    patterns = [
        r"(?:₹|rs\.?|inr)\s*([0-9][0-9,]*?(?:\.\d+)?)\s*(?:to|\-|–|—|up\s*to|upto)\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)",
        r"from\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)\s*(?:to|\-|–|—|up\s*to|upto)\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)",
    ]
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            a = _to_number(m.group(1))
            b = _to_number(m.group(2))
            if a is not None and b is not None:
                lo, hi = (a, b) if a <= b else (b, a)
                return lo, hi
    return None


def _extract_min_max_installment_from_text(text: str) -> Tuple[Optional[float], Optional[float]]:
    if not text:
        return None, None
    # Look for explicit ranges first
    range_res = _extract_range_amounts(text)
    if range_res:
        return range_res

    # Minimum/maximum wording patterns
    min_patterns = [
        r"(?:minimum|min\.?|starts?\s*from|starting\s*at|from)\s*(?:monthly\s*)?(?:install?ment|instal?ment|advance|subscription)?s?\s*(?:of|:)?\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)",
    ]
    max_patterns = [
        r"(?:maximum|max\.?|up\s*to|upto)\s*(?:monthly\s*)?(?:install?ment|instal?ment|advance|subscription)?s?\s*(?:of|:)?\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)",
        r"(?:up\s*to|upto)\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)",
    ]
    min_val: Optional[float] = None
    max_val: Optional[float] = None

    for pat in min_patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            min_val = _to_number(m.group(1))
            break
    for pat in max_patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            max_val = _to_number(m.group(1))
            break

    if min_val is not None or max_val is not None:
        return min_val, max_val

    # Fallback: amounts near installment-like words
    amounts: List[float] = []
    for m in re.finditer(r"(?:₹|rs\.?|inr)\s*([0-9][0-9,]*?(?:\.\d+)?)", text, flags=re.IGNORECASE):
        idx = m.start()
        window_start = max(0, idx - 60)
        window_end = idx + 60
        window = text[window_start:window_end].lower()
        if re.search(r"install?ment|instal?ment|advance|subscription|per\s*month|monthly", window):
            num = _to_number(m.group(1))
            if num is not None:
                amounts.append(num)
    if amounts:
        return (min(amounts), max(amounts))

    return None, None


def _extract_enrollment_fee_from_text(text: str) -> Optional[float]:
    if not text:
        return None
    lowered = text.lower()
    # Free/waived patterns
    free_patterns = [
        r"no\s+(?:enrol?l?ment|registration|joining|admission|processing)\s+(?:fee|charge)s?",
        r"(?:enrol?l?ment|registration|joining|admission)\s+(?:fee|charge)s?\s+(?:waived|free|not\s*applicable|n/\s*a)",
        r"free\s+(?:enrol?l?ment|registration|joining)",
        r"zero\s+(?:enrol?l?ment|registration|joining)\s+(?:fee|charge)s?",
    ]
    for pat in free_patterns:
        if re.search(pat, lowered, flags=re.IGNORECASE):
            return 0.0

    # Amount pattern near fee synonyms, avoid recurring monthly fees
    for m in re.finditer(
        r"(?:one[-\s]?time\s+)?(?:enrol?l?ment|registration|joining|admission|processing)\s+(?:fee|charge)s?\s*(?:of|:)?\s*(?:₹|rs\.?|inr)?\s*([0-9][0-9,]*?(?:\.\d+)?)",
        text,
        flags=re.IGNORECASE,
    ):
        span_end = m.end()
        tail = text[span_end: span_end + 24].lower()
        if re.search(r"per\s*month|/\s*month|monthly", tail):
            continue
        val = _to_number(m.group(1))
        if val is not None:
            return val
    # Also accept explicit ₹0 near fee
    for m in re.finditer(
        r"(?:enrol?l?ment|registration|joining|admission)\s+(?:fee|charge)s?[^\n]{0,20}?(?:₹|rs\.?|inr)\s*0\b",
        text,
        flags=re.IGNORECASE,
    ):
        return 0.0
    return None


def validate_extracted_data(data: Dict[str, Any], ocr_text: Optional[str] = None) -> Dict[str, Any]:
    """Validate and post-process extracted data.
    
    Args:
        data: Raw extracted data from LLM
        ocr_text: Optional raw OCR text for heuristic parsing when fields are missing
        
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
        # Use suggested values to infer min/max if missing
        nums = _parse_numbers_from_csv(cleaned["suggested_values"]) if isinstance(cleaned["suggested_values"], str) else []
        if nums:
            if cleaned.get("minimum_installment") in (None, ""):
                cleaned["minimum_installment"] = float(min(nums))
            if cleaned.get("maximum_installment") in (None, ""):
                cleaned["maximum_installment"] = float(max(nums))

    # Normalize numeric types for key fields if they arrived as strings
    for key in ["minimum_installment", "maximum_installment", "enrollment_fee"]:
        if key in cleaned and not isinstance(cleaned[key], (int, float)):
            num_val = _to_number(cleaned[key])
            cleaned[key] = num_val

    # Heuristic extraction from text when still missing
    if ocr_text:
        combined_text = "\n".join(
            [
                ocr_text,
                str(cleaned.get("description") or ""),
                str(cleaned.get("about_the_plan") or ""),
                str(cleaned.get("how_does_scheme_work") or ""),
            ]
        )
        # Min/Max installments
        if cleaned.get("minimum_installment") in (None, "") or cleaned.get("maximum_installment") in (None, ""):
            min_install, max_install = _extract_min_max_installment_from_text(combined_text)
            if cleaned.get("minimum_installment") in (None, "") and min_install is not None:
                cleaned["minimum_installment"] = float(min_install)
            if cleaned.get("maximum_installment") in (None, "") and max_install is not None:
                cleaned["maximum_installment"] = float(max_install)
            # If only one amount was confidently identified near installment wording, set both
            if (
                cleaned.get("minimum_installment") is not None
                and cleaned.get("maximum_installment") is None
            ):
                cleaned["maximum_installment"] = float(cleaned["minimum_installment"]) 
            if (
                cleaned.get("maximum_installment") is not None
                and cleaned.get("minimum_installment") is None
            ):
                cleaned["minimum_installment"] = float(cleaned["maximum_installment"]) 

        # Enrollment fee
        if cleaned.get("enrollment_fee") in (None, ""):
            fee = _extract_enrollment_fee_from_text(combined_text)
            if fee is not None:
                cleaned["enrollment_fee"] = float(fee)

    # Final sanity checks
    if (
        isinstance(cleaned.get("minimum_installment"), (int, float))
        and isinstance(cleaned.get("maximum_installment"), (int, float))
        and cleaned["minimum_installment"] > cleaned["maximum_installment"]
    ):
        # Swap to maintain logical order
        cleaned["minimum_installment"], cleaned["maximum_installment"] = (
            float(cleaned["maximum_installment"]),
            float(cleaned["minimum_installment"]),
        )
    
    return {
        "data": cleaned,
        "warnings": warnings,
        "errors": errors,
        "is_valid": len(errors) == 0,
    }

