# 🛒 StreetSmart AI – Street Vendor Digitalization Agent

> **Your AI-powered business partner for Indian street vendors.**  
> Built with Python, Streamlit, and IBM Granite via watsonx.ai.

## 🌟 Features

| Feature | Description |
|---|---|
| 👤 Business Profile Generator | Create a professional business profile |
| 💰 Smart Pricing Suggestions | Get pricing suggestions based on costs and market |
| 📱 UPI & QR Code Generator | UPI guidance and QR code generation |
| 📣 Marketing Content Generator | WhatsApp messages and promotional content |
| 🏛️ Government Schemes (RAG) | Explore government schemes using a local knowledge base |
| 📍 Business Visibility | Practical tips to attract local customers |
| 💬 Ask Anything | Ask business-related questions |

**Languages:** English, Hindi, Tamil and Marathi.

## 📁 Project Structure

```text
StreetSmart-AI/
├── app.py
├── ai_engine.py
├── requirements.txt
├── .env.example
├── README.md
├── .gitignore
├── assets/
└── knowledge_base/
    ├── index.json
    ├── government_schemes.md
    ├── digital_payments.md
    ├── business_tips.md
    └── marketing_guide.md
```

## ⚡ Quick Start

### Prerequisites
- Python 3.9 or higher
- pip

### 1. Clone the repository

```bash
git clone https://github.com/aajayraj007/Street-vendor-agent.git
cd Street-vendor-agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure IBM watsonx.ai

Create a `.env` file in the project folder using `.env.example` as a template.

Add your own credentials:

```env
WATSONX_API_KEY=your_api_key
WATSONX_PROJECT_ID=your_project_id
WATSONX_URL=https://us-south.ml.cloud.ibm.com
```

Never upload your actual `.env` file or API key to GitHub.

### 4. Run the application

```bash
streamlit run app.py
```

Open the local URL displayed in the terminal, usually `http://localhost:8501`.

## 🤖 IBM watsonx.ai Integration

The application is designed to use IBM watsonx.ai Runtime with IBM Granite for AI-powered business assistance.

The application may provide Demo Mode responses when IBM credentials or Runtime access are unavailable. A successful live IBM model response is required to confirm the integration.

## 🧠 Knowledge Base and RAG

The project uses local Markdown documents and a lightweight JSON index to retrieve relevant information.

Knowledge base topics include:
- Government schemes and business loans
- Digital payments and UPI
- Pricing and business management
- Marketing and customer engagement

## 🏗️ Architecture

```text
User
  |
  v
Streamlit Application (app.py)
  |
  v
AI Engine (ai_engine.py)
  |
  +---- Local Knowledge Base (RAG)
  |
  +---- IBM watsonx.ai Runtime
             |
             v
         IBM Granite
  |
  v
Business-focused response
```

## 🔒 Security

- API credentials are stored in `.env`.
- `.env` is excluded through `.gitignore`.
- `.env.example` contains placeholders only.
- Never commit or share API keys.

## 🧪 Testing

Test the application using different vendor profiles and business questions.

Example scenarios:
- Tea stall in Chennai
- Vegetable vendor in Mumbai
- Fruit seller in Delhi
- Small food stall in Pune

Check business profiles, pricing suggestions, QR generation, marketing content, government scheme information and multilingual responses.

## 📄 License

This project is developed for educational and demonstration purposes.

---

**Made with ❤️ for India's street vendors | Powered by IBM technology**