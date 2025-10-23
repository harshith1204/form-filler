# Quick Start Guide - Plan Details Extractor

Get up and running in 3 simple steps!

## 🚀 Quick Start

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Set Up Your API Key
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your Groq API key
# GROQ_API_KEY=your_actual_api_key_here
```

### Step 3: Run the Application
```bash
# Option 1: Use the helper script
./run_app.sh

# Option 2: Run directly
streamlit run streamlit_app.py
```

That's it! The app will open in your browser at `http://localhost:8501`

## 📸 How to Use

1. **Upload**: Drag and drop or browse to select plan images
2. **Extract**: Click "Extract Plan Details" button  
3. **Review**: Check the structured data for each plan
4. **Download**: Save all plans as JSON

## 🔑 Getting a Groq API Key

1. Visit [https://console.groq.com](https://console.groq.com)
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key
5. Copy and paste it into your `.env` file

## 📋 Sample Data Structure

Each plan will have fields like:
```json
{
  "scheme_name": "Gold Savings Plan",
  "duration_months": 12,
  "plan_type": "Installment",
  "minimum_installment": 1000,
  "eligible_products": ["Gold", "Diamond"],
  "description": "Monthly savings plan with benefits",
  ...
}
```

## 🆘 Need Help?

- Check `STREAMLIT_README.md` for detailed documentation
- Ensure Tesseract OCR is installed on your system
- Verify your images are clear and readable

---

Happy extracting! 🎉
