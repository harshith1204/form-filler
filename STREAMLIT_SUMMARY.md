# 📄 Plan Details Extractor - Streamlit Interface

## What Was Created

I've created a complete Streamlit web application that allows you to upload images and extract structured plan details using OCR and AI. Here's what's included:

### New Files Created

1. **`streamlit_app.py`** - Main Streamlit application
2. **`STREAMLIT_README.md`** - Detailed documentation
3. **`QUICKSTART.md`** - Quick start guide
4. **`.env.example`** - Environment configuration template
5. **`run_app.sh`** - Helper script to run the app
6. **Updated `requirements.txt`** - Added Streamlit dependency

## Features

### 🎨 User Interface
- Clean, modern web interface
- Drag-and-drop image upload
- Multi-file upload support
- Real-time progress tracking
- Interactive form fields for each plan

### 🔍 Data Extraction
- **OCR Processing**: Extracts text from uploaded images using Tesseract
- **AI-Powered Structuring**: Uses Groq API to parse and structure the data
- **Multi-Plan Support**: Processes multiple plan images in one session
- **Comprehensive Fields**: Extracts 18+ different plan attributes

### 📊 Plan Details Extracted

Each uploaded image can extract:

#### Basic Information
- Scheme Name
- Short Name  
- Business Name
- Store Name

#### Financial Details
- Duration (months)
- Plan Type (Amount/Gold Protection/Installment)
- Minimum Installment
- Maximum Installment
- Enrollment Fee

#### Configuration
- Minimum Redemption Month
- Installment Gap (Step/Interval)
- Suggested Values
- Eligible Products (Gold/Diamond/Silver)

#### Descriptions & Rules
- Description (short highlight)
- About the Plan (detailed explanation)
- Early Redemption Rules
- Foreclosure Rules
- Jeweller Benefit Structure
- How Does the Scheme Work?
- How to Redeem?

### 💾 Export Features
- Download all extracted plans as JSON
- View raw OCR text for each image
- Organized, structured output

## Installation & Setup

### Prerequisites
1. Python 3.8 or higher
2. Tesseract OCR installed on your system
3. Groq API key

### Installation Steps

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install Tesseract OCR
# Ubuntu/Debian:
sudo apt-get install tesseract-ocr

# macOS:
brew install tesseract

# Windows: Download from
# https://github.com/UB-Mannheim/tesseract/wiki

# 3. Set up environment variables
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

## Running the Application

### Method 1: Using the Helper Script (Recommended)
```bash
./run_app.sh
```

### Method 2: Direct Streamlit Command
```bash
streamlit run streamlit_app.py
```

The application will open automatically in your default browser at `http://localhost:8501`

## How to Use

### Step 1: Upload Images
- Click "Browse files" or drag and drop your plan images
- Supported formats: PNG, JPG, JPEG, BMP, TIFF
- You can upload multiple images at once

### Step 2: Configure (Optional)
- Select OCR language from sidebar if needed (default: English)
- Available languages: English, Spanish, French, German, Hindi

### Step 3: Extract Data
- Click the "🚀 Extract Plan Details" button
- Wait for processing (progress bar will show status)
- Each image is processed sequentially

### Step 4: Review Results
- Structured data is displayed in organized form fields
- Each plan has its own section with all extracted details
- Expand "View Raw OCR Text" to see original extracted text

### Step 5: Export (Optional)
- Click "💾 Download All Plans as JSON"
- Click "📥 Download JSON" to save the file
- Use the JSON data in your applications

## Example JSON Output

```json
[
  {
    "scheme_name": "Gold Savings Plan",
    "short_name": "GSP",
    "business_name": "ABC Jewellers",
    "store_name": "Main Branch",
    "duration_months": 12,
    "plan_type": "Installment",
    "minimum_installment": 1000,
    "maximum_installment": 10000,
    "enrollment_fee": 100,
    "minimum_redemption_month": 11,
    "installment_gap": 1,
    "suggested_values": "2000, 3000, 5000",
    "eligible_products": ["Gold", "Diamond"],
    "description": "Monthly savings plan with special benefits",
    "about_the_plan": "This plan allows you to save monthly...",
    "early_redemption_rules": "Available after 6 months with penalty",
    "foreclosure_rules": "Can be foreclosed anytime after minimum period",
    "jeweller_benefit_structure": "Additional 1 month benefit on completion",
    "how_does_scheme_work": "Pay monthly installments for specified duration...",
    "how_to_redeem": "Visit store with receipt and ID after completion period"
  }
]
```

## Architecture

The application follows this flow:

```
1. User uploads image(s)
   ↓
2. Streamlit saves to temporary file
   ↓
3. OCR extracts text using Tesseract (ocr.py)
   ↓
4. Groq AI structures text into JSON (groq_client.py)
   ↓
5. Streamlit displays structured data
   ↓
6. User can export as JSON
```

## Configuration Options

Edit `.env` file to customize:

```bash
# Required: Your Groq API key
GROQ_API_KEY=your_key_here

# Optional: Model selection (default: llama-3.1-70b-versatile)
GROQ_MODEL=llama-3.1-70b-versatile

# Optional: Default OCR language (default: eng)
OCR_LANG=eng
```

## Troubleshooting

### Issue: "GROQ_API_KEY not found"
**Solution**: Create a `.env` file with your API key:
```bash
cp .env.example .env
# Edit .env and add: GROQ_API_KEY=your_actual_key
```

### Issue: Poor OCR accuracy
**Solutions**:
- Ensure images are high resolution (300+ DPI recommended)
- Make sure text is clear and not blurry
- Try adjusting the OCR language setting
- Ensure good contrast between text and background

### Issue: Tesseract not found
**Solution**: Install Tesseract OCR for your OS (see Installation section)

### Issue: Extraction returns empty/null fields
**Solutions**:
- Check the raw OCR text to see what was detected
- Ensure the image contains the relevant information
- Try a clearer/higher quality image
- Verify the text format matches what's expected

## Technical Stack

- **Frontend**: Streamlit (Python web framework)
- **OCR**: Pytesseract (Tesseract wrapper)
- **Image Processing**: Pillow (PIL)
- **AI/LLM**: Groq API (for structured extraction)
- **Data Format**: JSON

## Integration with Existing Code

The Streamlit app uses your existing modules:
- `ocr.py` - For image-to-text conversion
- `groq_client.py` - For AI-powered JSON extraction

It works independently without requiring the vector store (`pipeline.py`), making it lightweight and focused on direct image-to-structured-data conversion.

## Security Notes

- API keys are stored in `.env` file (not tracked by git)
- Temporary image files are automatically deleted after processing
- No data is stored persistently by the application
- All processing happens locally except for Groq API calls

## Next Steps

1. **Install dependencies**: Run `pip install -r requirements.txt`
2. **Get API key**: Sign up at [console.groq.com](https://console.groq.com)
3. **Configure**: Add your API key to `.env`
4. **Run**: Execute `./run_app.sh`
5. **Upload & Extract**: Start processing your plan images!

## Support

For issues or questions:
- Check the detailed docs in `STREAMLIT_README.md`
- Review the quick start guide in `QUICKSTART.md`
- Ensure all prerequisites are installed

---

Enjoy using the Plan Details Extractor! 🎉
