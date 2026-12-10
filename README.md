# 🛒 StreetSmart AI – Street Vendor Digitalization Agent

> **Your AI-powered business partner for Indian street vendors.**  
> Built with Python, Streamlit, and IBM Granite via watsonx.ai.

---

## 🌟 Features

| Feature | Description |
|---------|-------------|
| 👤 **Business Profile Generator** | Create a professional profile to share with customers |
| 💰 **Smart Pricing Suggestions** | AI-powered pricing based on your costs and local market |
| 📱 **UPI & QR Code Generator** | Step-by-step UPI setup + generate your own QR code |
| 📣 **Marketing Content Generator** | WhatsApp messages, social posts, festival announcements |
| 🏛️ **Government Schemes (RAG)** | Discover loans and benefits using local knowledge base |
| 📍 **Business Visibility** | Practical tips to get more customers locally |
| 💬 **Ask Anything** | Ask business questions in your language |

**Languages:** English, हिंदी (Hindi), தமிழ் (Tamil), मराठी (Marathi)

---

## 📁 Project Structure

```
StreetSmart-AI/
│
├── app.py                    # Main Streamlit application
├── ai_engine.py              # IBM Granite integration + RAG + demo mode
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .env                      # Your actual credentials (create from .env.example)
│
└── knowledge_base/           # Local RAG documents
    ├── index.json            # Document index with keywords
    ├── government_schemes.md # PM SVANidhi, MUDRA, PMEGP, etc.
    ├── digital_payments.md   # UPI setup, QR code, security tips
    ├── business_tips.md      # Pricing, record-keeping, growth strategies
    └── marketing_guide.md    # WhatsApp, Google My Business, social media
```

---

## ⚡ Quick Start

### Prerequisites
- Python 3.9 or higher
- pip

### Step 1: Clone or Download the Project

```bash
# If using git:
git clone https://github.com/your-username/StreetSmart-AI.git
cd StreetSmart-AI

# Or just navigate to the project folder:
cd path/to/StreetSmart-AI
```

### Step 2: Create a Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

```bash
# Copy the example file
cp .env.example .env        # macOS/Linux
copy .env.example .env      # Windows
```

Then open `.env` in a text editor and add your credentials (see [IBM Setup](#ibm-watsonxai-setup) below).

**The app works in Demo Mode without any credentials!** You can skip this step to test immediately.

### Step 5: Run the Application

```bash
streamlit run app.py
```

The app opens automatically at **http://localhost:8501** in your browser.

---

## 🤖 IBM watsonx.ai Setup

> **This step is optional.** The app runs in Demo Mode without IBM credentials.

### Getting IBM Credentials

1. **Create a free IBM Cloud account**: https://cloud.ibm.com/registration
2. **Get your API key**:
   - Go to https://cloud.ibm.com/iam/apikeys
   - Click **Create an IBM Cloud API key**
   - Copy and save the key (shown only once)
3. **Create a watsonx.ai project**:
   - Go to https://dataplatform.cloud.ibm.com
   - Click **New project** → **Create an empty project**
   - Copy the **Project ID** from: Manage → General
4. **Associate a Watson Machine Learning service** with your project (required for model inference)

### Configuring Credentials

Edit your `.env` file:

```env
WATSONX_API_KEY=your_actual_api_key_here
WATSONX_PROJECT_ID=your_actual_project_id_here
WATSONX_URL=https://us-south.ml.cloud.ibm.com
```

**Regional URLs:**

| Region | URL |
|--------|-----|
| Dallas (default) | `https://us-south.ml.cloud.ibm.com` |
| Frankfurt | `https://eu-de.ml.cloud.ibm.com` |
| London | `https://eu-gb.ml.cloud.ibm.com` |
| Tokyo | `https://jp-tok.ml.cloud.ibm.com` |
| Sydney | `https://au-syd.ml.cloud.ibm.com` |

### Model Used
- **IBM Granite 3.3 8B Instruct** (`ibm/granite-3-3-8b-instruct`)
- Multilingual, instruction-tuned, optimized for practical business advice

---

## 🧪 Testing the Application

### Demo Mode Testing (No IBM credentials needed)

1. Run `streamlit run app.py`
2. The sidebar shows **"⚠️ Demo Mode"**
3. Test all 7 features – they all return pre-written sample responses
4. QR code generation requires only the qrcode library (included in requirements)

### AI Mode Testing (With IBM credentials)

1. Configure `.env` with valid credentials
2. The sidebar shows **"✅ IBM Granite Connected"**
3. All generated content is personalized using IBM Granite
4. Test each feature with different inputs to see varied AI responses

### Feature-by-Feature Test Guide

| Feature | Test Input | Expected Output |
|---------|-----------|-----------------|
| Business Profile | Name: "Raju Tea Stall", Type: "Chai", Location: "Andheri, Mumbai" | Professional 2-3 paragraph profile |
| Smart Pricing | Product: "Cutting Chai", Cost: ₹3, Overhead: ₹1 | Pricing table with recommendations |
| UPI QR Code | UPI: "raju@paytm", Name: "Raju" | Downloadable green QR code PNG |
| Marketing | Business: "Raju Tea", Occasion: "Daily" | WhatsApp message + hashtags |
| Govt Schemes | Query: "loan for my business" | PM SVANidhi + MUDRA details |
| Visibility | Type: "Chai Stall", Location: "Andheri" | 5-7 actionable suggestions |
| Ask Anything | "How to price my chai?" | Detailed pricing guidance |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────┐
│                   app.py                     │
│           Streamlit Web Interface            │
│  (7 pages, multilingual, green-white theme)  │
└──────────────────┬──────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────┐
│               ai_engine.py                  │
│                                             │
│  ┌──────────────┐    ┌────────────────────┐ │
│  │  Local RAG   │    │  IBM Granite via   │ │
│  │  (keyword    │───▶│  watsonx.ai SDK    │ │
│  │   search)    │    │  (ibm-watsonx-ai)  │ │
│  └──────────────┘    └────────────────────┘ │
│          │                   │              │
│          │           Falls back to          │
│          │           Demo Mode if           │
│          │           no credentials         │
└──────────┼──────────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────────┐
│             knowledge_base/                  │
│  government_schemes.md   digital_payments.md │
│  business_tips.md        marketing_guide.md  │
│  index.json (keyword index)                  │
└─────────────────────────────────────────────┘
```

**Key Design Decisions:**
- **No database**: Knowledge stored in Markdown files for simplicity
- **Local RAG**: Simple keyword matching – no vector embeddings, no external services
- **Demo Mode**: Full fallback with meaningful pre-written responses
- **Multilingual**: UI strings and AI prompts adapted per language
- **Environment variables**: Credentials never hardcoded

---

## 🔒 Security Notes

- **Never commit `.env`** to version control – add it to `.gitignore`
- API keys are read exclusively from environment variables
- The `.env.example` file contains only placeholder values
- No credentials are logged or displayed in the UI

### Recommended `.gitignore` additions:
```
.env
__pycache__/
*.pyc
venv/
.venv/
```

---

## 🌐 Deployment Options

### Local (Development)
```bash
streamlit run app.py
```

### Streamlit Community Cloud (Free)
1. Push code to GitHub (without `.env`)
2. Go to https://share.streamlit.io
3. Connect your GitHub repo
4. Add secrets in the Streamlit Cloud dashboard under **Settings → Secrets**:
   ```toml
   WATSONX_API_KEY = "your_key"
   WATSONX_PROJECT_ID = "your_id"
   WATSONX_URL = "https://us-south.ml.cloud.ibm.com"
   ```

### Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: streamlit` | Run `pip install -r requirements.txt` |
| `ModuleNotFoundError: qrcode` | Run `pip install qrcode[pil]` |
| `ModuleNotFoundError: ibm_watsonx_ai` | Run `pip install ibm-watsonx-ai` |
| App shows Demo Mode even with credentials | Check `.env` file – make sure both `WATSONX_API_KEY` and `WATSONX_PROJECT_ID` are set |
| IBM API error in response | Verify Project ID is correct and WML service is associated with the project |
| QR code not generating | Make sure Pillow is installed: `pip install Pillow` |
| Sidebar navigation not working | Click the page button – do not press Enter in text fields first |

---

## 📊 Knowledge Base

The app includes 4 Markdown knowledge base documents:

| Document | Topics Covered |
|----------|---------------|
| `government_schemes.md` | PM SVANidhi, MUDRA, PMEGP, DAY-NULM, Stand-Up India, GST, state schemes |
| `digital_payments.md` | UPI setup, QR code, security, PM SVANidhi cashback, helplines |
| `business_tips.md` | Pricing strategies, location tips, record keeping, FSSAI, growth stages |
| `marketing_guide.md` | WhatsApp Business, Google My Business, social media, festival marketing |

### Adding More Knowledge
1. Create a new `.md` file in `knowledge_base/`
2. Add an entry to `knowledge_base/index.json` with relevant keywords
3. The RAG system will automatically use it for relevant queries

---

## 📄 License

This project is for educational and demonstration purposes.

---

*Made with ❤️ for India's 10 million street vendors | Powered by IBM Granite*
