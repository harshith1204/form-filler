from __future__ import annotations

from typing import Any, Dict, Optional, Tuple, List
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
   - minimum/maximum_installment (CONTEXT-BASED):
       • Use amounts explicitly tied to installments: lines mentioning "installment/instalment",
         "per month", "monthly", "advance".
       • Prefer ranges like "₹1,000 to ₹5,000 per month" or "₹1,000-₹5,000" when present.
       • If only a single monthly amount is given (e.g., "Pay ₹2,000 per month"), set both
         minimum and maximum to that value.
       • If a list of options is shown (e.g., "₹1000/2000/3000 per month" or "1000, 2000, 5000"),
         set minimum to the smallest and maximum to the largest option.
       • IGNORE unrelated amounts such as maturity value, total savings, benefits, discounts,
         making charges, VA/MC, interest, or lump-sum payment values.
   - enrollment_fee (CONTEXT-BASED):
       • Look for keywords: enrollment/enrolment, joining, registration, admission, processing,
         admin(istration) fee/charge.
       • If text says "no/zero/nil/free/waived" near those keywords, set to 0.
       • If an amount is given with those keywords, use that amount.
       • If not mentioned anywhere, set to null.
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
"""


def _normalize_amount_string_to_number(amount_str: str) -> Optional[float]:
    """Convert currency-like numeric strings (e.g., '₹1,000', 'Rs. 2,500/-') to float.
    Returns None if parsing fails.
    """
    if not amount_str:
        return None
    # Remove common currency tokens and formatting
    cleaned = amount_str
    cleaned = re.sub(r"(?i)[₹rs\s\.]+", "", cleaned)  # remove ₹, Rs, rs, spaces, dots
    cleaned = cleaned.replace("/-", "")
    cleaned = cleaned.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _find_amounts_with_currency_or_slash(line: str) -> List[float]:
    """Extract currency amounts from a line when marked with ₹/Rs or '/-'.
    Handles patterns like '₹1000/2000/3000 per month'.
    """
    results: List[float] = []
    # 1) Explicit currency markers
    for m in re.finditer(r"(?i)(?:₹|rs\.?)[\s]*([\d,]+(?:\.\d+)?)", line):
        num = _normalize_amount_string_to_number(m.group(0))
        if num is not None:
            results.append(num)
        # Attempt to parse trailing '/NUM' or ', NUM' options after the currency amount
        tail = line[m.end():]
        for n in re.findall(r"[\s]*(?:/|,)[\s]*([\d,]+(?:\.\d+)?)", tail):
            extra = _normalize_amount_string_to_number(n)
            if extra is not None:
                results.append(extra)

    # 2) Numbers followed by '/-'
    for m in re.finditer(r"([\d,]+(?:\.\d+)?)\s*/-", line):
        num = _normalize_amount_string_to_number(m.group(1))
        if num is not None:
            results.append(num)

    return results


def extract_installment_range_from_text(ocr_text: str) -> Tuple[Optional[float], Optional[float]]:
    """Infer min/max monthly installment amounts from OCR text using context cues.

    Strategy:
    - Look for lines mentioning installment context: 'installment/instalment', 'per month',
      'monthly', 'advance', '/month', 'pm'.
    - Extract currency-like amounts from those lines.
    - Derive min/max from all candidate amounts found in these contexts.
    """
    if not ocr_text:
        return None, None

    context_keywords = (
        "installment", "instalment", "per month", "monthly", "/month", "advance", " pm "
    )

    candidate_amounts: List[float] = []
    lines = ocr_text.splitlines()
    for idx, raw_line in enumerate(lines):
        line = raw_line.strip()
        lower_line = f" {line.lower()} "  # pad spaces for ' pm ' detection
        if any(kw in lower_line for kw in context_keywords):
            amounts = _find_amounts_with_currency_or_slash(line)
            candidate_amounts.extend(amounts)
            # If none found on this line, inspect neighbors that might carry the amount
            if not amounts:
                # Previous line
                if idx > 0:
                    prev_line = lines[idx - 1]
                    candidate_amounts.extend(_find_amounts_with_currency_or_slash(prev_line))
                # Next line
                if idx + 1 < len(lines):
                    next_line = lines[idx + 1]
                    candidate_amounts.extend(_find_amounts_with_currency_or_slash(next_line))

    if candidate_amounts:
        return min(candidate_amounts), max(candidate_amounts)

    # As a fallback, try to detect enumerations like '₹1000/2000/3000' anywhere in the text
    enum_matches = re.findall(r"(?i)(?:₹|rs\.?)[\s]*([\d,]+)(?:[\s]*/[\s]*([\d,]+))+", ocr_text)
    enum_values: List[float] = []
    for tup in enum_matches:
        for val in tup:
            num = _normalize_amount_string_to_number(val)
            if num is not None:
                enum_values.append(num)
    if enum_values:
        return min(enum_values), max(enum_values)

    return None, None


def extract_enrollment_fee_from_text(ocr_text: str) -> Optional[float]:
    """Infer enrollment/joining/registration/processing/admin fee from OCR text.

    Rules:
    - If 'no/zero/nil/free/waived' appears near the fee/charge keywords, return 0.
    - Else use the amount near those keywords if present.
    - Else return None (unknown/not mentioned).
    """
    if not ocr_text:
        return None

    text = ocr_text
    # Quick check for explicit free/waived phrases near fee/charge keywords
    free_patterns = [
        r"(?i)(no|nil|zero|free|waiv\w+)[\s\-]*(enrol?l?ment|joining|registration|admission|processing|admin\w*)[\s\-]*(fee|charge\w*)",
        r"(?i)(enrol?l?ment|joining|registration|admission|processing|admin\w*)[\s\-]*(fee|charge\w*)[\s\-]*(?:is\s*)?(no|nil|zero|free|waiv\w+)",
        r"(?i)(no\s*(?:enrol?l?ment|joining|registration)\s*(?:fee|charge\w*))",
    ]
    for pat in free_patterns:
        if re.search(pat, text):
            return 0.0

    # Amount near fee/charge keywords (same line preferred)
    # We'll scan line by line for proximity
    fee_kw = re.compile(r"(?i)(enrol?l?ment|joining|registration|admission|processing|admin\w*)[\s\-]*(fee|charge\w*)")
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        if fee_kw.search(line):
            amounts = _find_amounts_with_currency_or_slash(line)
            if not amounts:
                # try neighbors
                if idx > 0:
                    amounts.extend(_find_amounts_with_currency_or_slash(lines[idx - 1]))
                if idx + 1 < len(lines):
                    amounts.extend(_find_amounts_with_currency_or_slash(lines[idx + 1]))
            if amounts:
                return float(amounts[0])

    return None


def validate_extracted_data(data: Dict[str, Any], ocr_text: Optional[str] = None) -> Dict[str, Any]:
    """Validate and post-process extracted data.
    
    Args:
        data: Raw extracted data from LLM
        ocr_text: Raw OCR text for context-aware filtering of numeric fields
        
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

    # Context-aware filtering using OCR text
    if ocr_text:
        # Derive installment range from context
        ctx_min, ctx_max = extract_installment_range_from_text(ocr_text)

        # If suggested values exist and context didn't yield anything, derive from them
        if (ctx_min is None or ctx_max is None) and isinstance(cleaned.get("suggested_values"), str):
            number_candidates = [
                _normalize_amount_string_to_number(x)
                for x in re.findall(r"[\d,]+(?:\.\d+)?", cleaned["suggested_values"]) or []
            ]
            number_candidates = [n for n in number_candidates if n is not None]
            if number_candidates:
                ctx_min = min(number_candidates) if ctx_min is None else ctx_min
                ctx_max = max(number_candidates) if ctx_max is None else ctx_max

        # Apply context-derived min/max if available
        if ctx_min is not None and ctx_max is not None:
            prev_min = cleaned.get("minimum_installment")
            prev_max = cleaned.get("maximum_installment")
            cleaned["minimum_installment"] = float(ctx_min)
            cleaned["maximum_installment"] = float(ctx_max)
            if prev_min != cleaned["minimum_installment"] or prev_max != cleaned["maximum_installment"]:
                warnings.append(
                    "minimum_installment/maximum_installment adjusted based on context near 'monthly/installment' keywords"
                )

        # Enrollment fee context
        ctx_fee = extract_enrollment_fee_from_text(ocr_text)
        if ctx_fee is not None:
            prev_fee = cleaned.get("enrollment_fee")
            cleaned["enrollment_fee"] = float(ctx_fee)
            if prev_fee != cleaned["enrollment_fee"]:
                if ctx_fee == 0.0:
                    warnings.append("enrollment_fee set to 0 based on 'no/zero/free/waived' wording")
                else:
                    warnings.append("enrollment_fee adjusted based on nearby fee/charge keywords")
    
    return {
        "data": cleaned,
        "warnings": warnings,
        "errors": errors,
        "is_valid": len(errors) == 0,
    }

