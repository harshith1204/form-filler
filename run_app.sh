#!/bin/bash

# Plan Details Extractor - Streamlit Runner
# This script helps you run the Streamlit application

echo "🚀 Starting Plan Details Extractor..."
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  Warning: .env file not found!"
    echo "Creating .env from .env.example..."
    cp .env.example .env
    echo "✅ Please edit .env and add your GROQ_API_KEY before continuing."
    echo ""
    read -p "Press Enter to continue once you've set up your .env file..."
fi

# Check if GROQ_API_KEY is set
source .env
if [ -z "$GROQ_API_KEY" ] || [ "$GROQ_API_KEY" = "your_groq_api_key_here" ]; then
    echo "❌ Error: GROQ_API_KEY is not set in .env file"
    echo "Please edit .env and add your Groq API key."
    exit 1
fi

# Check if tesseract is installed
if ! command -v tesseract &> /dev/null; then
    echo "⚠️  Warning: Tesseract OCR not found!"
    echo "Please install Tesseract:"
    echo "  - Ubuntu/Debian: sudo apt-get install tesseract-ocr"
    echo "  - macOS: brew install tesseract"
    echo ""
fi

# Run Streamlit
echo "✅ Configuration OK!"
echo "Starting Streamlit application..."
echo ""
streamlit run streamlit_app.py
