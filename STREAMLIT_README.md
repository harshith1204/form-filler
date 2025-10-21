# Plan Details Extractor - Streamlit Interface

A beautiful and intuitive web interface for extracting structured plan details from uploaded images using OCR and AI-powered text extraction.

## Features

✨ **Easy Image Upload**: Drag and drop or browse to upload multiple plan images
📊 **Structured Data Extraction**: Automatically extracts all plan details into organized fields
🔍 **OCR Processing**: Uses Tesseract OCR for text extraction from images
🤖 **AI-Powered**: Leverages Groq's LLM for intelligent data structuring
💾 **Export to JSON**: Download all extracted plans as a JSON file
🌍 **Multi-language Support**: Supports English, Spanish, French, German, and Hindi OCR

## Extracted Plan Fields

The application extracts the following details from each plan:

- **Basic Information**: Scheme Name, Short Name, Business Name, Store Name
- **Financial Details**: Duration, Plan Type, Min/Max Installment, Enrollment Fee
- **Configuration**: Minimum Redemption Month, Installment Gap, Suggested Values
- **Eligible Products**: Gold, Diamond, Silver
- **Descriptions**: Short description and detailed explanation
- **Rules**: Early Redemption Rules, Foreclosure Rules
- **Benefits**: Jeweller Benefit Structure
- **Procedures**: How the scheme works, How to redeem

## Installation

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Install Tesseract OCR** (if not already installed):
   
   - **Ubuntu/Debian**:
     ```bash
     sudo apt-get install tesseract-ocr
     ```
   
   - **macOS**:
     ```bash
     brew install tesseract
     ```
   
   - **Windows**: Download from [GitHub Tesseract releases](https://github.com/UB-Mannheim/tesseract/wiki)

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env and add your GROQ_API_KEY
   ```

## Usage

1. **Start the Streamlit application**:
   ```bash
   streamlit run streamlit_app.py
   ```

2. **Open your browser** to the URL shown (typically `http://localhost:8501`)

3. **Upload images**:
   - Click on "Browse files" or drag and drop your plan images
   - Supports PNG, JPG, JPEG, BMP, and TIFF formats
   - You can upload multiple images at once

4. **Configure settings** (optional):
   - Select OCR language from the sidebar if your images contain non-English text

5. **Extract data**:
   - Click the "🚀 Extract Plan Details" button
   - Wait for processing to complete
   - Review the extracted structured data for each plan

6. **Export results**:
   - Click "💾 Download All Plans as JSON" to save the extracted data

## Configuration

Edit the `.env` file to configure:

- `GROQ_API_KEY`: Your Groq API key (required)
- `GROQ_MODEL`: The Groq model to use (default: `llama-3.1-70b-versatile`)
- `OCR_LANG`: Default OCR language (default: `eng`)

## Supported Languages

- `eng` - English
- `spa` - Spanish
- `fra` - French
- `deu` - German
- `hin` - Hindi

For additional languages, you may need to install extra Tesseract language packs.

## Example Workflow

1. Upload images of plan documents or brochures
2. The app performs OCR to extract text from images
3. AI processes the text to identify and structure plan details
4. Review and verify extracted information
5. Download structured data as JSON for further use

## Troubleshooting

### Error: "GROQ_API_KEY not found"
- Make sure you've created a `.env` file with your API key
- Verify the API key is correct and active

### Poor OCR results
- Ensure images are clear and high-resolution
- Try adjusting the OCR language setting
- Use images with good contrast and minimal noise

### Extraction errors
- Check that the uploaded image contains plan details
- Verify the image text is readable
- Review the raw OCR output in the expander to see what was detected

## Technical Details

The application uses:
- **Streamlit**: For the web interface
- **Pytesseract**: For OCR text extraction
- **Groq API**: For AI-powered JSON extraction
- **PIL (Pillow)**: For image processing

## License

See the main project LICENSE file for details.
