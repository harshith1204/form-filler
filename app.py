from __future__ import annotations

import os
import tempfile
from typing import Any, Dict, List

import streamlit as st
from PIL import Image

from ocr import image_to_text
from groq_client import GroqJSONClient
from dotenv import load_dotenv

load_dotenv()

# Define the Plan Details Schema
PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "scheme_name": {"type": "string"},
        "short_name": {"type": "string"},
        "business_name": {"type": "string"},
        "store_name": {"type": "string"},
        "duration_months": {"type": ["integer", "null"]},
        "plan_type": {"type": "string", "enum": ["Amount", "Gold Protection", "Installment"]},
        "minimum_installment": {"type": ["number", "null"]},
        "maximum_installment": {"type": ["number", "null"]},
        "enrollment_fee": {"type": ["number", "null"]},
        "minimum_redemption_month": {"type": ["integer", "null"]},
        "installment_gap": {"type": ["integer", "null"]},
        "suggested_values": {"type": "string"},
        "eligible_products": {"type": "array", "items": {"type": "string", "enum": ["Gold", "Diamond", "Silver"]}},
        "description": {"type": "string"},
        "about_the_plan": {"type": "string"},
        "early_redemption_rules": {"type": "string"},
        "foreclosure_rules": {"type": "string"},
        "jeweller_benefit_structure": {"type": "string"},
        "how_does_scheme_work": {"type": "string"},
        "how_to_redeem": {"type": "string"}
    }
}


def extract_plan_from_image(image_file, lang: str = "eng", backend: str = "easyocr") -> Dict[str, Any]:
    """Extract plan details from an uploaded image."""
    # Save uploaded file to temp location
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp_file:
        tmp_file.write(image_file.read())
        tmp_path = tmp_file.name
    
    try:
        # Extract text using OCR
        ocr_text = image_to_text(tmp_path, lang=lang, backend=backend)
        
        # Use Groq to extract structured data
        groq_client = GroqJSONClient()
        plan_data = groq_client.extract_json(ocr_text, PLAN_SCHEMA)
        
        return {
            "success": True,
            "plan_data": plan_data,
            "ocr_text": ocr_text
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "ocr_text": ""
        }
    finally:
        # Clean up temp file
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def display_plan_details(plan_data: Dict[str, Any], index: int):
    """Display extracted plan details in a structured format."""
    st.subheader(f"📋 Plan {index + 1}: {plan_data.get('scheme_name', 'Unnamed Plan')}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Basic Information**")
        st.text_input("Scheme Name", value=plan_data.get("scheme_name", ""), key=f"scheme_{index}", disabled=True)
        st.text_input("Short Name", value=plan_data.get("short_name", ""), key=f"short_{index}", disabled=True)
        st.text_input("Business Name", value=plan_data.get("business_name", ""), key=f"business_{index}", disabled=True)
        st.text_input("Store Name", value=plan_data.get("store_name", ""), key=f"store_{index}", disabled=True)
        
        st.markdown("**Financial Details**")
        st.number_input("Duration (months)", value=plan_data.get("duration_months") or 0, key=f"duration_{index}", disabled=True)
        st.text_input("Plan Type", value=plan_data.get("plan_type", ""), key=f"type_{index}", disabled=True)
        st.number_input("Minimum Installment", value=plan_data.get("minimum_installment") or 0.0, key=f"min_{index}", disabled=True)
        st.number_input("Maximum Installment", value=plan_data.get("maximum_installment") or 0.0, key=f"max_{index}", disabled=True)
        st.number_input("Enrollment Fee", value=plan_data.get("enrollment_fee") or 0.0, key=f"enroll_{index}", disabled=True)
    
    with col2:
        st.markdown("**Plan Configuration**")
        st.number_input("Minimum Redemption Month", value=plan_data.get("minimum_redemption_month") or 0, key=f"redeem_{index}", disabled=True)
        st.number_input("Installment Gap", value=plan_data.get("installment_gap") or 0, key=f"gap_{index}", disabled=True)
        st.text_input("Suggested Values", value=plan_data.get("suggested_values", ""), key=f"suggested_{index}", disabled=True)
        
        eligible_products = plan_data.get("eligible_products", [])
        if eligible_products:
            st.text_input("Eligible Products", value=", ".join(eligible_products), key=f"products_{index}", disabled=True)
        else:
            st.text_input("Eligible Products", value="", key=f"products_{index}", disabled=True)
    
    st.markdown("**Description & Details**")
    st.text_area("Description", value=plan_data.get("description", ""), key=f"desc_{index}", height=80, disabled=True)
    st.text_area("About the Plan", value=plan_data.get("about_the_plan", ""), key=f"about_{index}", height=100, disabled=True)
    
    st.markdown("**Rules & Procedures**")
    st.text_area("Early Redemption Rules", value=plan_data.get("early_redemption_rules", ""), key=f"early_{index}", height=80, disabled=True)
    st.text_area("Foreclosure Rules", value=plan_data.get("foreclosure_rules", ""), key=f"foreclosure_{index}", height=80, disabled=True)
    st.text_area("Jeweller Benefit Structure", value=plan_data.get("jeweller_benefit_structure", ""), key=f"jeweller_{index}", height=80, disabled=True)
    st.text_area("How Does the Scheme Work?", value=plan_data.get("how_does_scheme_work", ""), key=f"work_{index}", height=100, disabled=True)
    st.text_area("How to Redeem?", value=plan_data.get("how_to_redeem", ""), key=f"redeem_how_{index}", height=80, disabled=True)
    
    st.divider()


def main():
    st.set_page_config(
        page_title="Plan Details Extractor",
        page_icon="📄",
        layout="wide"
    )
    
    st.title("📄 Plan Details Extractor")
    st.markdown("""
    Upload images containing plan details, and this tool will automatically extract 
    structured information using OCR and AI-powered text extraction.
    """)
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        lang = st.selectbox(
            "OCR Language",
            options=["eng", "spa", "fra", "deu", "hin"],
            index=0,
            help="Select the language of the text in your images"
        )
        
        st.markdown("---")
        ocr_backend = st.selectbox(
            "OCR Backend",
            options=["easyocr", "tesseract"],
            index=0,
            help="Choose OCR engine. EasyOCR is more accurate on photos and scans."
        )
        st.markdown("### 📋 Extracted Fields")
        st.markdown("""
        - Scheme Name
        - Short Name
        - Business Name
        - Store Name
        - Duration (months)
        - Plan Type
        - Installment Details
        - Enrollment Fee
        - Redemption Rules
        - And more...
        """)
        
        # Check for API key
        if not os.getenv("GROQ_API_KEY"):
            st.error("⚠️ GROQ_API_KEY not found in environment variables!")
            st.markdown("Please set your GROQ_API_KEY to use this application.")
    
    # File uploader
    uploaded_files = st.file_uploader(
        "Upload Plan Images",
        type=["png", "jpg", "jpeg", "bmp", "tiff"],
        accept_multiple_files=True,
        help="Upload one or more images containing plan details"
    )
    
    if uploaded_files:
        st.success(f"✅ {len(uploaded_files)} file(s) uploaded")
        
        # Process button
        if st.button("🚀 Extract Plan Details", type="primary"):
            
            # Initialize session state for results if not exists
            if 'extraction_results' not in st.session_state:
                st.session_state.extraction_results = []
            
            st.session_state.extraction_results = []
            
            # Progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for idx, uploaded_file in enumerate(uploaded_files):
                status_text.text(f"Processing {uploaded_file.name}...")
                
                # Display image
                with st.expander(f"🖼️ Image {idx + 1}: {uploaded_file.name}"):
                    image = Image.open(uploaded_file)
                    st.image(image, caption=uploaded_file.name, use_container_width=True)
                    
                    # Reset file pointer for processing
                    uploaded_file.seek(0)
                
                # Extract plan details
                result = extract_plan_from_image(uploaded_file, lang=lang, backend=ocr_backend)
                st.session_state.extraction_results.append(result)
                
                # Update progress
                progress_bar.progress((idx + 1) / len(uploaded_files))
            
            status_text.text("✅ Extraction complete!")
            st.balloons()
        
        # Display results if available
        if 'extraction_results' in st.session_state and st.session_state.extraction_results:
            st.markdown("---")
            st.header("📊 Extracted Plan Details")
            
            # Summary
            successful = sum(1 for r in st.session_state.extraction_results if r.get("success"))
            st.info(f"Successfully extracted {successful} out of {len(st.session_state.extraction_results)} plans")
            
            # Display each plan
            for idx, result in enumerate(st.session_state.extraction_results):
                if result.get("success"):
                    display_plan_details(result["plan_data"], idx)
                    
                    # Show OCR text in expander
                    with st.expander(f"📝 View Raw OCR Text (Plan {idx + 1})"):
                        st.text_area(
                            "OCR Output",
                            value=result.get("ocr_text", ""),
                            height=200,
                            key=f"ocr_{idx}",
                            disabled=True
                        )
                else:
                    st.error(f"❌ Failed to extract plan {idx + 1}: {result.get('error', 'Unknown error')}")
            
            # Download JSON
            st.markdown("---")
            if st.button("💾 Download All Plans as JSON"):
                import json
                plans_json = json.dumps(
                    [r["plan_data"] for r in st.session_state.extraction_results if r.get("success")],
                    indent=2
                )
                st.download_button(
                    label="📥 Download JSON",
                    data=plans_json,
                    file_name="extracted_plans.json",
                    mime="application/json"
                )


if __name__ == "__main__":
    main()

