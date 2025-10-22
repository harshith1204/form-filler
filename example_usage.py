"""
Example usage of the enhanced savings scheme extraction system.

This file demonstrates various ways to use the improved prompting and extraction methods.
"""

from __future__ import annotations

import os
from typing import Dict, Any

from dotenv import load_dotenv
load_dotenv()

from ocr import image_to_text
from groq_client import GroqJSONClient
from pipeline import OcrRagPipeline
from savings_scheme_schema import (
    SAVINGS_SCHEME_SCHEMA,
    FIELD_CATEGORIES,
    get_extraction_instructions,
    validate_extracted_data,
)


# ============================================================================
# Example 1: Basic Extraction with Enhanced Prompting
# ============================================================================

def example_basic_extraction(image_path: str) -> Dict[str, Any]:
    """Extract savings scheme data from a single image using enhanced prompting."""
    
    print("=" * 80)
    print("Example 1: Basic Extraction with Enhanced Prompting")
    print("=" * 80)
    
    # Step 1: OCR
    print(f"\n1. Running OCR on {image_path}...")
    ocr_text = image_to_text(image_path, lang="eng", backend="easyocr")
    print(f"   Extracted {len(ocr_text)} characters")
    
    # Step 2: Enhanced extraction
    print("\n2. Extracting structured data with enhanced prompts...")
    client = GroqJSONClient()
    
    custom_instructions = get_extraction_instructions()
    extracted_data = client.extract_json(
        ocr_text,
        SAVINGS_SCHEME_SCHEMA,
        custom_instructions=custom_instructions,
    )
    
    # Step 3: Validation
    print("\n3. Validating extracted data...")
    validation_result = validate_extracted_data(extracted_data)
    
    print(f"\n   ✓ Validation: {'PASSED' if validation_result['is_valid'] else 'FAILED'}")
    print(f"   ✓ Warnings: {len(validation_result['warnings'])}")
    print(f"   ✓ Errors: {len(validation_result['errors'])}")
    
    if validation_result['warnings']:
        print("\n   Warnings:")
        for warning in validation_result['warnings']:
            print(f"     - {warning}")
    
    if validation_result['errors']:
        print("\n   Errors:")
        for error in validation_result['errors']:
            print(f"     - {error}")
    
    return validation_result


# ============================================================================
# Example 2: Multi-Pass Extraction with RAG
# ============================================================================

def example_multi_pass_extraction(image_paths: list[str]) -> Dict[str, Any]:
    """Extract using multi-pass approach for better accuracy."""
    
    print("\n" + "=" * 80)
    print("Example 2: Multi-Pass Extraction with RAG Pipeline")
    print("=" * 80)
    
    # Step 1: Initialize pipeline and index images
    print(f"\n1. Indexing {len(image_paths)} images...")
    pipeline = OcrRagPipeline(index_path=".faiss/example_index.bin")
    documents = pipeline.index_images(image_paths, lang="eng", backend="easyocr")
    print(f"   Created {len(documents)} document chunks")
    
    # Step 2: Multi-pass extraction
    print("\n2. Running multi-pass extraction...")
    print("   This queries different parts of the document for different field types")
    
    result = pipeline.extract_structured_multi_pass(
        SAVINGS_SCHEME_SCHEMA,
        FIELD_CATEGORIES,
        custom_instructions=get_extraction_instructions(),
    )
    
    # Step 3: Validation
    print("\n3. Validating results...")
    validation_result = validate_extracted_data(result)
    
    print(f"\n   ✓ Scheme: {validation_result['data'].get('scheme_name', 'N/A')}")
    print(f"   ✓ Duration: {validation_result['data'].get('duration_months', 'N/A')} months")
    print(f"   ✓ Min Installment: ₹{validation_result['data'].get('minimum_installment', 'N/A')}")
    print(f"   ✓ Max Installment: ₹{validation_result['data'].get('maximum_installment', 'N/A')}")
    
    return validation_result


# ============================================================================
# Example 3: Extraction with Confidence Scoring
# ============================================================================

def example_confidence_extraction(image_path: str) -> Dict[str, Any]:
    """Extract with confidence scores for manual review flagging."""
    
    print("\n" + "=" * 80)
    print("Example 3: Extraction with Confidence Scoring")
    print("=" * 80)
    
    # Step 1: OCR
    print(f"\n1. Running OCR on {image_path}...")
    ocr_text = image_to_text(image_path, lang="eng", backend="easyocr")
    
    # Step 2: Extract with confidence
    print("\n2. Extracting with confidence scoring...")
    client = GroqJSONClient()
    
    result = client.extract_with_confidence(
        ocr_text,
        SAVINGS_SCHEME_SCHEMA,
        custom_instructions=get_extraction_instructions(),
    )
    
    # Step 3: Analyze confidence scores
    print("\n3. Confidence Analysis:")
    confidence_scores = result['confidence']
    
    high_conf = {k: v for k, v in confidence_scores.items() if v >= 0.8}
    medium_conf = {k: v for k, v in confidence_scores.items() if 0.5 <= v < 0.8}
    low_conf = {k: v for k, v in confidence_scores.items() if v < 0.5}
    
    print(f"\n   High Confidence (≥0.8): {len(high_conf)} fields")
    for field, conf in sorted(high_conf.items(), key=lambda x: -x[1])[:5]:
        print(f"     ✓ {field}: {conf:.2f}")
    
    print(f"\n   Medium Confidence (0.5-0.8): {len(medium_conf)} fields")
    for field, conf in sorted(medium_conf.items(), key=lambda x: -x[1])[:5]:
        print(f"     ⚠ {field}: {conf:.2f}")
    
    print(f"\n   Low Confidence (<0.5): {len(low_conf)} fields")
    for field, conf in sorted(low_conf.items(), key=lambda x: x[1])[:5]:
        print(f"     ✗ {field}: {conf:.2f} - REVIEW NEEDED")
    
    return result


# ============================================================================
# Example 4: Targeted Field Extraction
# ============================================================================

def example_targeted_extraction(image_paths: list[str], target_fields: list[str]) -> Dict[str, Any]:
    """Extract only specific fields using targeted queries."""
    
    print("\n" + "=" * 80)
    print("Example 4: Targeted Field Extraction")
    print("=" * 80)
    
    print(f"\n1. Target fields: {', '.join(target_fields)}")
    
    # Create focused schema
    focused_schema = {
        "type": "object",
        "properties": {
            field: SAVINGS_SCHEME_SCHEMA["properties"][field]
            for field in target_fields
            if field in SAVINGS_SCHEME_SCHEMA["properties"]
        },
    }
    
    # Index documents
    print(f"\n2. Indexing {len(image_paths)} images...")
    pipeline = OcrRagPipeline(index_path=".faiss/targeted_index.bin")
    pipeline.index_images(image_paths, lang="eng", backend="easyocr")
    
    # Extract with targeted query
    print("\n3. Running targeted extraction...")
    query_map = {
        "financial": "What are the installment amounts, fees, and financial terms?",
        "rules": "What are the redemption, foreclosure, and early withdrawal rules?",
        "products": "What products are eligible for this savings scheme?",
    }
    
    # Auto-select best query based on target fields
    query = "Extract the specified fields from the savings scheme document"
    if any(f in target_fields for f in ["minimum_installment", "maximum_installment", "enrollment_fee"]):
        query = query_map["financial"]
    elif any(f in target_fields for f in ["early_redemption_rules", "foreclosure_rules"]):
        query = query_map["rules"]
    elif "eligible_products" in target_fields:
        query = query_map["products"]
    
    result = pipeline.extract_structured(
        focused_schema,
        question=query,
        k=8,
        custom_instructions=get_extraction_instructions(),
    )
    
    print("\n4. Extracted fields:")
    for field in target_fields:
        value = result.get(field, "N/A")
        print(f"   • {field}: {value}")
    
    return result


# ============================================================================
# Example 5: Batch Processing with Quality Metrics
# ============================================================================

def example_batch_processing(image_paths: list[str]) -> Dict[str, Any]:
    """Process multiple scheme documents and generate quality report."""
    
    print("\n" + "=" * 80)
    print("Example 5: Batch Processing with Quality Metrics")
    print("=" * 80)
    
    results = []
    client = GroqJSONClient()
    
    print(f"\n1. Processing {len(image_paths)} documents...")
    
    for i, image_path in enumerate(image_paths, 1):
        print(f"\n   Processing document {i}/{len(image_paths)}: {image_path}")
        
        try:
            # OCR
            ocr_text = image_to_text(image_path, lang="eng", backend="easyocr")
            
            # Extract
            extracted = client.extract_json(
                ocr_text,
                SAVINGS_SCHEME_SCHEMA,
                custom_instructions=get_extraction_instructions(),
            )
            
            # Validate
            validation = validate_extracted_data(extracted)
            
            results.append({
                "image": image_path,
                "success": validation["is_valid"],
                "data": validation["data"],
                "warnings": validation["warnings"],
                "errors": validation["errors"],
            })
            
            status = "✓ SUCCESS" if validation["is_valid"] else "✗ FAILED"
            print(f"     {status}")
            
        except Exception as e:
            print(f"     ✗ ERROR: {str(e)}")
            results.append({
                "image": image_path,
                "success": False,
                "error": str(e),
            })
    
    # Generate report
    print("\n2. Quality Report:")
    successful = sum(1 for r in results if r.get("success"))
    total_warnings = sum(len(r.get("warnings", [])) for r in results)
    total_errors = sum(len(r.get("errors", [])) for r in results)
    
    print(f"\n   ✓ Success Rate: {successful}/{len(results)} ({successful/len(results)*100:.1f}%)")
    print(f"   ⚠ Total Warnings: {total_warnings}")
    print(f"   ✗ Total Errors: {total_errors}")
    
    # Field completeness
    print("\n3. Field Completeness:")
    field_counts = {}
    for result in results:
        if result.get("success"):
            for field, value in result["data"].items():
                if value is not None and value != "":
                    field_counts[field] = field_counts.get(field, 0) + 1
    
    for field, count in sorted(field_counts.items(), key=lambda x: -x[1])[:10]:
        completeness = count / successful * 100 if successful > 0 else 0
        print(f"   • {field}: {count}/{successful} ({completeness:.1f}%)")
    
    return {
        "results": results,
        "success_rate": successful / len(results) if results else 0,
        "field_completeness": field_counts,
    }


# ============================================================================
# Main execution
# ============================================================================

if __name__ == "__main__":
    # Example image paths (replace with your actual images)
    single_image = "example_scheme.jpg"
    multi_images = ["scheme_page1.jpg", "scheme_page2.jpg"]
    
    # Uncomment the examples you want to run:
    
    # Example 1: Basic enhanced extraction
    # result1 = example_basic_extraction(single_image)
    
    # Example 2: Multi-pass RAG extraction
    # result2 = example_multi_pass_extraction(multi_images)
    
    # Example 3: Confidence scoring
    # result3 = example_confidence_extraction(single_image)
    
    # Example 4: Targeted field extraction
    # target_fields = ["scheme_name", "duration_months", "minimum_installment", "eligible_products"]
    # result4 = example_targeted_extraction(multi_images, target_fields)
    
    # Example 5: Batch processing
    # batch_images = ["scheme1.jpg", "scheme2.jpg", "scheme3.jpg"]
    # result5 = example_batch_processing(batch_images)
    
    print("\n" + "=" * 80)
    print("Examples completed! Uncomment the examples you want to run.")
    print("=" * 80)
