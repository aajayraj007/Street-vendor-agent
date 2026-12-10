"""
ai_engine.py – IBM Granite / watsonx.ai integration with local RAG and demo mode.

Environment variables read (loaded from .env automatically):
  WATSONX_API_KEY    – IBM Cloud IAM API key
  WATSONX_PROJECT_ID – watsonx.ai project ID
  WATSONX_URL        – (optional) regional endpoint, defaults to us-south

Demo Mode activates automatically when credentials are absent or the SDK is
not installed – all seven features remain fully functional in demo mode.
"""

import os
import json
from pathlib import Path

# Load .env here as well so ai_engine works correctly when imported before
# app.py has had a chance to call load_dotenv() (e.g. during testing or
# when Streamlit reloads modules in a non-deterministic order).
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(override=False)   # never overwrite vars already set in the environment
except ImportError:
    pass   # python-dotenv not installed; rely on vars already in os.environ

# ---------------------------------------------------------------------------
# Optional IBM dependency – gracefully degraded to demo mode if not installed
# ---------------------------------------------------------------------------
IBM_SDK_AVAILABLE = False
IBM_SDK_ERROR: str = ""

try:
    from ibm_watsonx_ai import APIClient, Credentials
    from ibm_watsonx_ai.foundation_models import ModelInference
    IBM_SDK_AVAILABLE = True
except ImportError as _e:
    IBM_SDK_ERROR = str(_e)

# ---------------------------------------------------------------------------
# Knowledge base (local RAG)
# ---------------------------------------------------------------------------
KB_DIR = Path(__file__).parent / "knowledge_base"
KB_INDEX_PATH = KB_DIR / "index.json"


def _load_kb_index() -> dict:
    """Load the knowledge-base index JSON."""
    if KB_INDEX_PATH.exists():
        with open(KB_INDEX_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"documents": []}


def _load_document(filename: str) -> str:
    """Load a markdown document from the knowledge base."""
    path = KB_DIR / filename
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def retrieve_context(query: str, top_k: int = 2) -> str:
    """
    Simple keyword-based retrieval from the local knowledge base.
    Returns concatenated relevant document sections as context.
    """
    index = _load_kb_index()
    query_lower = query.lower()
    scored: list[tuple[int, dict]] = []

    for doc in index.get("documents", []):
        score = 0
        for kw in doc.get("keywords", []):
            if kw.lower() in query_lower:
                score += 2
        for section in doc.get("sections", []):
            if any(word in section.lower() for word in query_lower.split()):
                score += 1
        if score > 0:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_docs = scored[:top_k]

    context_parts = []
    for _, doc in top_docs:
        content = _load_document(doc["file"])
        if content:
            # Keep first 1500 chars per doc to stay within token limits
            context_parts.append(f"## {doc['title']}\n\n{content[:1500]}")

    return "\n\n---\n\n".join(context_parts)


# ---------------------------------------------------------------------------
# IBM watsonx.ai client
# ---------------------------------------------------------------------------

WATSONX_URL_DEFAULT = "https://us-south.ml.cloud.ibm.com"
# Confirmed available on this watsonx.ai project (queried 2026-12-10).
# Previously ibm/granite-3-3-8b-instruct caused a model-not-found error.
MODEL_ID = "ibm/granite-4-h-small"

# Module-level singleton so the authenticated client is built once per process
# and reused across all feature calls, not rebuilt on every button click.
_cached_model: "ModelInference | None" = None
_cached_model_key: str = ""   # tracks which credentials were used to build it


def _get_credentials() -> tuple[str, str, str]:
    """
    Read credentials from environment variables.
    Returns (api_key, project_id, url).
    Values are empty strings when not configured.
    The raw key is NEVER logged or stored beyond this function.
    """
    api_key = os.getenv("WATSONX_API_KEY", "").strip()
    project_id = os.getenv("WATSONX_PROJECT_ID", "").strip()
    url = os.getenv("WATSONX_URL", WATSONX_URL_DEFAULT).strip() or WATSONX_URL_DEFAULT
    return api_key, project_id, url


def is_ibm_configured() -> bool:
    """Return True if the IBM SDK is installed and both required credentials are set."""
    if not IBM_SDK_AVAILABLE:
        return False
    api_key, project_id, _ = _get_credentials()
    return bool(api_key) and bool(project_id)


def get_ibm_status() -> tuple[bool, str]:
    """
    Return (is_configured, human_readable_status_message).
    The message never contains the API key or any secret value.
    """
    if not IBM_SDK_AVAILABLE:
        reason = "ibm-watsonx-ai SDK not installed."
        if IBM_SDK_ERROR:
            reason += f" (Install error: {IBM_SDK_ERROR})"
        reason += " Run: pip install ibm-watsonx-ai"
        return False, reason

    api_key, project_id, url = _get_credentials()
    if not api_key:
        return False, "WATSONX_API_KEY is not set in the .env file."
    if not project_id:
        return False, "WATSONX_PROJECT_ID is not set in the .env file."

    # Mask the key: show only first 4 and last 4 characters
    masked = api_key[:4] + "****" + api_key[-4:] if len(api_key) > 8 else "****"
    return True, f"Credentials loaded. Key: {masked} | Project: {project_id} | URL: {url}"


# Chat parameters used with model.chat() – these are plain dict keys, not
# GenTextParamsMetaNames, because the chat endpoint uses a different schema.
_CHAT_PARAMS = {
    "max_tokens": 800,
    "temperature": 0.7,
    "top_p": 0.9,
}


def _build_model() -> "ModelInference | None":
    """
    Build (or return the cached) ModelInference instance.

    Uses the chat() API endpoint (non-deprecated) instead of generate_text().
    Credentials are NEVER included in error messages.
    """
    global _cached_model, _cached_model_key

    if not is_ibm_configured():
        return None

    api_key, project_id, url = _get_credentials()
    # Cache key uses project_id and url only – never the secret key
    cache_key = f"{project_id}|{url}"

    if _cached_model is not None and _cached_model_key == cache_key:
        return _cached_model

    try:
        credentials = Credentials(url=url, api_key=api_key)
        client = APIClient(credentials=credentials, project_id=project_id)
        # No params passed here – they are supplied per-call in generate_with_ibm()
        model = ModelInference(
            model_id=MODEL_ID,
            api_client=client,
        )
        _cached_model = model
        _cached_model_key = cache_key
        return model
    except Exception as exc:
        # Scrub any potential credential echo from the exception message
        err_str = str(exc)
        api_key, _, _ = _get_credentials()
        if api_key and api_key in err_str:
            err_str = err_str.replace(api_key, "****")
        _build_model._last_error = err_str
        _cached_model = None
        _cached_model_key = ""
        return None


_build_model._last_error = ""   # stores the last connection error (no secrets)


def generate_with_ibm(prompt: str) -> str:
    """
    Call IBM Granite via the watsonx.ai chat endpoint (non-deprecated).

    The prompt string is split into system and user turns so the chat API
    receives properly structured messages.  Falls back to a single user
    message if the prompt does not contain the expected role markers.

    Returns the generated text, or an error token starting with '[IBM'.
    Never returns or logs the API key.
    """
    model = _build_model()
    if model is None:
        err = getattr(_build_model, "_last_error", "")
        if err:
            return f"[IBM Connection Error: {err}]"
        return ""   # SDK not installed or credentials absent → demo mode

    try:
        # Parse the structured prompt produced by build_rag_prompt()
        messages = _prompt_to_messages(prompt)
        response = model.chat(messages=messages, params=_CHAT_PARAMS)
        text = response["choices"][0]["message"]["content"]
        return text.strip() if text else ""
    except Exception as exc:
        err_str = str(exc)
        api_key, _, _ = _get_credentials()
        if api_key and api_key in err_str:
            err_str = err_str.replace(api_key, "****")
        return f"[IBM API Error: {err_str}]"


def _prompt_to_messages(prompt: str) -> list[dict]:
    """
    Convert a <|system|>…<|user|>…<|assistant|> formatted prompt string
    into the messages list expected by model.chat().

    Falls back to a single user message if the markers are absent.
    """
    import re as _re
    # Match the structured prompt format used in build_rag_prompt()
    system_match = _re.search(r"<\|system\|>\n(.*?)\n<\|user\|>", prompt, _re.DOTALL)
    user_match   = _re.search(r"<\|user\|>\n(.*?)\n<\|assistant\|>", prompt, _re.DOTALL)

    if system_match and user_match:
        return [
            {"role": "system", "content": system_match.group(1).strip()},
            {"role": "user",   "content": user_match.group(1).strip()},
        ]
    # Fallback: treat entire prompt as user message (strips role tags if present)
    clean = _re.sub(r"<\|[^|]+\|>\n?", "", prompt).strip()
    return [{"role": "user", "content": clean}]


# ---------------------------------------------------------------------------
# Demo-mode: dynamic response generators using actual user inputs
# ---------------------------------------------------------------------------

def _demo_business_profile(
    vendor_name: str, business_type: str, location: str,
    products: str, years: str, usp: str, lang: str
) -> str:
    """Generate a business profile filled with the user's actual details."""
    # Derive suggested hours from business type
    if any(w in business_type.lower() for w in ["food", "tiffin", "chai", "tea"]):
        hours = "6:00 AM – 10:00 AM | 5:00 PM – 9:00 PM"
    elif any(w in business_type.lower() for w in ["vegetable", "fruit"]):
        hours = "6:00 AM – 11:00 AM | 4:00 PM – 7:00 PM"
    else:
        hours = "9:00 AM – 8:00 PM"

    # City keyword for Google Maps hint
    loc_parts = location.split(",")
    city = loc_parts[-1].strip() if len(loc_parts) > 1 else location.strip()

    templates = {
        "en": f"""**Business Profile: {vendor_name}**

📍 **Location**: {location}
🕐 **Operating Hours**: {hours}
🛒 **Business Type**: {business_type}

**What We Offer:**
{chr(10).join(f"- {p.strip()}" for p in products.split(",") if p.strip())}

**Our Story:** {usp}

**Experience:** {years} in business, proudly serving the community.

**Contact & Payment:**
- WhatsApp: Display your number at the stall
- Accepts: Cash, UPI, PhonePe, Google Pay, Paytm
- Google Maps: Search "{vendor_name} {city}"

**Why Choose {vendor_name}?**
Trusted by local customers for quality and consistency. Fresh products every day.
Regular customers enjoy special discounts and loyalty rewards!

*📲 Follow us on WhatsApp for daily specials and updates.*""",

        "hi": f"""**व्यवसाय प्रोफ़ाइल: {vendor_name}**

📍 **स्थान**: {location}
🕐 **समय**: {hours}
🛒 **व्यवसाय प्रकार**: {business_type}

**हम क्या बेचते हैं:**
{chr(10).join(f"- {p.strip()}" for p in products.split(",") if p.strip())}

**हमारी विशेषता:** {usp}

**अनुभव:** {years} से व्यवसाय कर रहे हैं।

**संपर्क और भुगतान:**
- WhatsApp नंबर स्टॉल पर दिखाएं
- नकद, UPI, PhonePe, Google Pay स्वीकार

**{vendor_name} को क्यों चुनें?**
{city} में विश्वसनीय और गुणवत्तापूर्ण सेवा। रोज़ ताज़ा माल। नियमित ग्राहकों को छूट!""",

        "ta": f"""**வணிக சுயவிவரம்: {vendor_name}**

📍 **இடம்**: {location}
🕐 **நேரம்**: {hours}
🛒 **வணிக வகை**: {business_type}

**என்ன விற்கிறோம்:**
{chr(10).join(f"- {p.strip()}" for p in products.split(",") if p.strip())}

**எங்கள் சிறப்பு:** {usp}

**அனுபவம்:** {years} ஆண்டுகளாக சேவை செய்கிறோம்.

**தொடர்பு மற்றும் பணம்:**
- WhatsApp எண்ணை கடையில் வையுங்கள்
- பணம், UPI, PhonePe, Google Pay ஏற்கப்படுகிறது

**{vendor_name} ஏன் தேர்வு செய்ய வேண்டும்?**
{city} இல் நம்பகமான, தரமான சேவை. தினமும் புதிய பொருட்கள். வழக்கமான வாடிக்கையாளர்களுக்கு தள்ளுபடி!""",

        "mr": f"""**व्यवसाय प्रोफाइल: {vendor_name}**

📍 **ठिकाण**: {location}
🕐 **वेळ**: {hours}
🛒 **व्यवसाय प्रकार**: {business_type}

**आम्ही काय विकतो:**
{chr(10).join(f"- {p.strip()}" for p in products.split(",") if p.strip())}

**आमची विशेषता:** {usp}

**अनुभव:** {years} व्यवसायात आहोत.

**संपर्क आणि पेमेंट:**
- WhatsApp नंबर स्टॉलवर दाखवा
- रोख, UPI, PhonePe, Google Pay स्वीकारले

**{vendor_name} का निवडावे?**
{city} मध्ये विश्वासू आणि दर्जेदार सेवा. दररोज ताजे माल. नियमित ग्राहकांना सूट!"""
    }
    return templates.get(lang, templates["en"])


def _demo_pricing(
    product_name: str, raw_cost: float, overhead_cost: float,
    competitor_price: float, business_type: str, lang: str
) -> str:
    """Generate a pricing response using the user's actual numbers."""
    total_cost = raw_cost + overhead_cost
    # Calculate tiered selling prices
    min_price = round(total_cost * 1.25, 0)       # 25% margin (minimum viable)
    good_price = round(total_cost * 1.4, 0)        # 40% margin (recommended)
    premium_price = round(total_cost * 1.6, 0)     # 60% margin (premium)
    # Respect competitor pricing
    if competitor_price > 0 and good_price > competitor_price * 1.1:
        good_price = round(competitor_price * 0.95, 0)
    combo_price = round(good_price * 2.5, 0)       # 3-unit bundle

    good_margin = round(((good_price - total_cost) / good_price) * 100)
    premium_margin = round(((premium_price - total_cost) / premium_price) * 100)
    min_margin = round(((min_price - total_cost) / min_price) * 100)

    templates = {
        "en": f"""**Smart Pricing Suggestions for {product_name}**

**📊 Your Cost Analysis:**
| Cost Component | Amount |
|---|---|
| Raw material cost/unit | ₹{raw_cost:.1f} |
| Overhead (gas/pack/transport)/unit | ₹{overhead_cost:.1f} |
| **Total cost/unit** | **₹{total_cost:.1f}** |
| Competitor's price | ₹{competitor_price:.0f} |

**💰 Recommended Pricing for {product_name}:**
| Strategy | Price | Profit Margin |
|---|---|---|
| Minimum (break-even+) | ₹{min_price:.0f} | {min_margin}% |
| **Recommended ✅** | **₹{good_price:.0f}** | **{good_margin}%** |
| Premium (festival/special) | ₹{premium_price:.0f} | {premium_margin}% |

**📦 Bundle / Combo Pricing:**
- Sell 2–3 units as a combo at ₹{combo_price:.0f} (perceived saving for customer, higher order value for you)

**💡 Tips to Increase Profit for {business_type}:**
1. Use the **Recommended ₹{good_price:.0f}** as your everyday price
2. During festivals and peak hours, charge the **Premium ₹{premium_price:.0f}**
3. Offer a combo deal at ₹{combo_price:.0f} — customers love value bundles
4. For bulk/catering orders: apply a 10% discount but only on orders above 20 units
5. If competitor charges ₹{competitor_price:.0f}, your recommended price keeps you competitive

**⚠️ Never price below ₹{min_price:.0f}** — that is your break-even minimum.""",

        "hi": f"""**{product_name} के लिए स्मार्ट मूल्य सुझाव**

**📊 आपका लागत विश्लेषण:**
| लागत | राशि |
|---|---|
| कच्चे माल की लागत/इकाई | ₹{raw_cost:.1f} |
| ओवरहेड (गैस/पैकेजिंग)/इकाई | ₹{overhead_cost:.1f} |
| **कुल लागत/इकाई** | **₹{total_cost:.1f}** |
| प्रतिस्पर्धी की कीमत | ₹{competitor_price:.0f} |

**💰 {product_name} के लिए अनुशंसित मूल्य:**
| रणनीति | मूल्य | लाभ मार्जिन |
|---|---|---|
| न्यूनतम | ₹{min_price:.0f} | {min_margin}% |
| **अनुशंसित ✅** | **₹{good_price:.0f}** | **{good_margin}%** |
| प्रीमियम (त्योहार) | ₹{premium_price:.0f} | {premium_margin}% |

**कॉम्बो ऑफर:** 2-3 इकाई = ₹{combo_price:.0f} (ग्राहकों को मूल्य लगेगा, आपकी बिक्री बढ़ेगी)

**⚠️ कभी भी ₹{min_price:.0f} से कम में न बेचें** — यह आपकी न्यूनतम लागत है।""",

        "ta": f"""**{product_name} க்கான ஸ்மார்ட் விலை ஆலோசனை**

**📊 உங்கள் செலவு பகுப்பாய்வு:**
| செலவு | தொகை |
|---|---|
| மூலப்பொருள் செலவு/யூனிட் | ₹{raw_cost:.1f} |
| மேல்செலவு/யூனிட் | ₹{overhead_cost:.1f} |
| **மொத்த செலவு/யூனிட்** | **₹{total_cost:.1f}** |
| போட்டியாளர் விலை | ₹{competitor_price:.0f} |

**💰 {product_name} க்கான பரிந்துரைக்கப்பட்ட விலை:**
| உத்தி | விலை | லாப மார்ஜின் |
|---|---|---|
| குறைந்தபட்சம் | ₹{min_price:.0f} | {min_margin}% |
| **பரிந்துரை ✅** | **₹{good_price:.0f}** | **{good_margin}%** |
| பிரீமியம் (திருவிழா) | ₹{premium_price:.0f} | {premium_margin}% |

**காம்போ சலுகை:** 2-3 யூனிட் = ₹{combo_price:.0f}

**⚠️ ₹{min_price:.0f} க்கும் குறைவாக விற்காதீர்கள்** — இது உங்கள் குறைந்தபட்ச செலவு.""",

        "mr": f"""**{product_name} साठी स्मार्ट किंमत सूचना**

**📊 तुमचा खर्च विश्लेषण:**
| खर्च | रक्कम |
|---|---|
| कच्च्या मालाचा खर्च/युनिट | ₹{raw_cost:.1f} |
| ओव्हरहेड खर्च/युनिट | ₹{overhead_cost:.1f} |
| **एकूण खर्च/युनिट** | **₹{total_cost:.1f}** |
| स्पर्धकाची किंमत | ₹{competitor_price:.0f} |

**💰 {product_name} साठी शिफारस केलेली किंमत:**
| धोरण | किंमत | नफा मार्जिन |
|---|---|---|
| किमान | ₹{min_price:.0f} | {min_margin}% |
| **शिफारस ✅** | **₹{good_price:.0f}** | **{good_margin}%** |
| प्रीमियम (सण) | ₹{premium_price:.0f} | {premium_margin}% |

**कॉम्बो ऑफर:** 2-3 युनिट = ₹{combo_price:.0f}

**⚠️ कधीही ₹{min_price:.0f} पेक्षा कमी किंमतीत विकू नका** — हा तुमचा किमान खर्च आहे."""
    }
    return templates.get(lang, templates["en"])


def _demo_marketing(
    business_name: str, business_type: str, products: str,
    target_audience: str, occasion: str, lang: str
) -> str:
    """Generate marketing content using the user's actual business details."""
    product_list = [p.strip() for p in products.split(",") if p.strip()]
    first_product = product_list[0] if product_list else products
    hashtag_name = business_name.replace(" ", "").replace("'", "")
    # Build product string for messages
    prod_str = ", ".join(product_list[:3]) if len(product_list) > 1 else products

    templates = {
        "en": f"""**Marketing Content for {business_name}**

---
**📱 WhatsApp Status Message:**
"🌟 {business_name} is OPEN! 🌟
{prod_str} – Fresh every day ❤️
Serving {target_audience}
💳 UPI/Cash accepted | Come visit us!"

---
**📣 Daily Special Announcement:**
"TODAY'S SPECIAL ⭐ at {business_name}!
{first_product} – at our best price today!
{occasion} offer – limited time only 🕖
📍 Visit us or WhatsApp to order!"

---
**🎉 {occasion} Promotional Post:**
"Celebrating {occasion} with {business_name}! 🎊
Special {occasion} offer on {prod_str}
Perfect for {target_audience}!
Pre-orders welcome | Limited availability
📲 WhatsApp us to book your order!"

---
**⭐ Customer Appreciation Post:**
"Thank you to all our loyal customers! 🙏
{business_name} is growing because of YOU.
We promise to keep serving fresh {first_product} every day.
Share this with someone who'd love our {business_type}!
#ThankYou #{hashtag_name}"

---
**💡 Hashtags to Use:**
#{hashtag_name} #{business_type.replace(" ","").replace("/","")} #StreetVendor #FreshDaily #UPIAccepted #IndiaStreetFood""",

        "hi": f"""**{business_name} के लिए मार्केटिंग सामग्री**

---
**📱 WhatsApp स्टेटस:**
"🌟 {business_name} खुल गया है! 🌟
{prod_str} – रोज़ ताज़ा ❤️
{target_audience} के लिए | UPI/नकद स्वीकार"

---
**📣 आज का विशेष ({occasion}):**
"आज का स्पेशल ⭐ {business_name} पर!
{first_product} – आज विशेष कीमत पर!
{occasion} ऑफर – सीमित समय के लिए 🕖"

---
**🎉 {occasion} प्रमोशन:**
"{occasion} पर {business_name} की ओर से शुभकामनाएं! 🎊
{prod_str} पर स्पेशल ऑफर
{target_audience} के लिए | Pre-order WhatsApp करें"

---
**#हैशटैग:** #{hashtag_name} #StreetFood #FreshDaily #UPIAccepted""",

        "ta": f"""**{business_name} க்கான சந்தைப்படுத்தல் உள்ளடக்கம்**

---
**📱 WhatsApp நிலை:**
"🌟 {business_name} திறந்திருக்கிறது! 🌟
{prod_str} – தினமும் புதிதாக ❤️
{target_audience} க்காக | UPI/பணம் ஏற்கப்படுகிறது"

---
**📣 இன்றைய சிறப்பு ({occasion}):**
"இன்றைய சிறப்பு ⭐ {business_name} இல்!
{first_product} – இன்று சிறப்பு விலையில்!
{occasion} சலுகை – குறைந்த நேரம் மட்டுமே 🕖"

---
**🎉 {occasion} விளம்பரம்:**
"{occasion} சிறப்பு {business_name} இல்! 🎊
{prod_str} மீது சிறப்பு சலுகை
{target_audience} க்கு | WhatsApp செய்து முன்பதிவு செய்யுங்கள்"

---
**#ஹேஷ்டேக்:** #{hashtag_name} #தெருவணிகம் #புதுமையானது #UPIஏற்கப்படுகிறது""",

        "mr": f"""**{business_name} साठी मार्केटिंग सामग्री**

---
**📱 WhatsApp स्टेटस:**
"🌟 {business_name} उघडले आहे! 🌟
{prod_str} – दररोज ताजे ❤️
{target_audience} साठी | UPI/रोख स्वीकारले"

---
**📣 आजचे विशेष ({occasion}):**
"आजचे स्पेशल ⭐ {business_name} मध्ये!
{first_product} – आज विशेष किंमतीत!
{occasion} ऑफर – मर्यादित वेळ 🕖"

---
**🎉 {occasion} जाहिरात:**
"{occasion} निमित्त {business_name} कडून शुभेच्छा! 🎊
{prod_str} वर विशेष ऑफर
{target_audience} साठी | WhatsApp करा"

---
**#हॅशटॅग:** #{hashtag_name} #स्ट्रीटफूड #ताजेदररोज #UPIस्वीकारले"""
    }
    return templates.get(lang, templates["en"])


def _demo_schemes(query_text: str, state: str, lang: str) -> str:
    """Generate a schemes response incorporating the user's query and state."""
    state_note = f"in {state}" if state and state != "General (All India)" else "across India"
    is_food = any(w in query_text.lower() for w in ["food", "tiffin", "chai", "vegetable", "fruit"])
    fssai_note = "\n\n---\n**🍽️ FSSAI Registration** (for food vendors)\n- Basic registration: Only ₹100/year\n- Register at foscos.fssai.gov.in\n- Required by law; builds customer trust" if is_food else ""

    templates = {
        "en": f"""**Government Schemes for Street Vendors {state_note}**

*Based on your query: "{query_text}"*

---
**🏦 PM SVANidhi – Most Relevant for You**
- **Loan**: ₹10,000 → ₹20,000 → ₹50,000 (after timely repayments)
- **No collateral** required for the first loan
- **7% interest subsidy** on timely repayment
- **₹1,200/year cashback** for using digital payments (UPI)

**How to Apply:**
1. Visit www.pmsvanidhi.mohua.gov.in or use the mobile app
2. Contact your nearest Common Service Centre (CSC)
3. Visit your local municipality (Urban Local Body)

**Documents Required:**
- Aadhaar Card (mandatory)
- Voter ID or any government photo ID
- Mobile number linked to Aadhaar
- Passport-size photo
- Certificate of Vending (if available — apply at ULB if you don't have one)

---
**💰 MUDRA Loan (For Growth)**
- Shishu: Up to ₹50,000 | Kishore: Up to ₹5 lakhs | Tarun: Up to ₹10 lakhs
- Apply at any public/private bank or www.mudra.org.in
- No collateral for Shishu loans{fssai_note}

---
**📋 Certificate of Vending**
- Protects your legal right to operate in your location
- Required for PM SVANidhi loan
- Apply at your local Urban Local Body (municipality) office

---
**💡 Next Step:** Visit your nearest municipality office with your Aadhaar card to start the process for PM SVANidhi. It is the fastest way to get a loan as a street vendor.""",

        "hi": f"""**{state_note} में सरकारी योजनाएं**

*आपके प्रश्न के आधार पर: "{query_text}"*

---
**🏦 PM SVANidhi – आपके लिए सबसे उपयुक्त**
- **ऋण**: ₹10,000 → ₹20,000 → ₹50,000 (समय पर चुकाने पर)
- **कोई गारंटी नहीं** पहले ऋण के लिए
- **7% ब्याज सब्सिडी**
- **₹1,200/वर्ष कैशबैक** डिजिटल भुगतान के लिए

**आवेदन कैसे करें:**
1. www.pmsvanidhi.mohua.gov.in पर जाएं
2. नजदीकी CSC केंद्र पर जाएं
3. स्थानीय नगरपालिका (ULB) में जाएं

**जरूरी दस्तावेज:** आधार कार्ड, फोटो, मोबाइल नंबर{fssai_note}

---
**💰 MUDRA ऋण:** ₹50,000 तक बिना गारंटी के किसी भी बैंक से""",

        "ta": f"""**{state_note} இல் அரசு திட்டங்கள்**

*உங்கள் கேள்வி: "{query_text}"*

---
**🏦 PM SVANidhi – உங்களுக்கு மிகவும் பொருத்தமானது**
- **கடன்**: ₹10,000 → ₹20,000 → ₹50,000 (சரியான நேரத்தில் திருப்பிச் செலுத்தினால்)
- **உத்தரவாதம் தேவையில்லை** முதல் கடனுக்கு
- **7% வட்டி மானியம்**
- **₹1,200/ஆண்டு கேஷ்பேக்** டிஜிட்டல் பரிவர்த்தனைகளுக்கு

**விண்ணப்பிக்கும் முறை:**
1. www.pmsvanidhi.mohua.gov.in இல் பதிவு செய்யுங்கள்
2. அருகிலுள்ள CSC மையம் அல்லது உள்ளாட்சி அலுவலகம்

**தேவையான ஆவணங்கள்:** ஆதார் அட்டை, புகைப்படம், மொபைல் எண்{fssai_note}

---
**💰 MUDRA கடன்:** எந்த வங்கியிலும் ₹50,000 வரை உத்தரவாதம் இல்லாமல்""",

        "mr": f"""**{state_note} साठी सरकारी योजना**

*तुमच्या प्रश्नाच्या आधारे: "{query_text}"*

---
**🏦 PM SVANidhi – तुमच्यासाठी सर्वात उपयुक्त**
- **कर्ज**: ₹10,000 → ₹20,000 → ₹50,000 (वेळेवर परतफेड केल्यावर)
- **कोणतीही हमी नाही** पहिल्या कर्जासाठी
- **7% व्याज सबसिडी**
- **₹1,200/वर्ष कॅशबॅक** डिजिटल व्यवहारांसाठी

**अर्ज कसा करावा:**
1. www.pmsvanidhi.mohua.gov.in वर जा
2. जवळच्या CSC केंद्र किंवा नगरपालिका कार्यालयात जा

**आवश्यक कागदपत्रे:** आधार कार्ड, फोटो, मोबाइल नंबर{fssai_note}

---
**💰 MUDRA कर्ज:** कोणत्याही बँकेतून ₹50,000 पर्यंत हमीशिवाय"""
    }
    return templates.get(lang, templates["en"])


def _demo_visibility(
    business_type: str, location: str,
    current_channels: str, budget: str, lang: str
) -> str:
    """Generate visibility suggestions using the user's actual business details."""
    loc_parts = location.split(",")
    city = loc_parts[-1].strip() if len(loc_parts) > 1 else location.strip()
    area = loc_parts[0].strip() if loc_parts else location.strip()
    is_free = "0" in budget or "Free" in budget

    templates = {
        "en": f"""**Local Business Visibility Strategy for {business_type} in {location}**

*Current channels: {current_channels} | Budget: {budget}*

---
**🗺️ Step 1 – Get on Google (Free, Takes 10 minutes)**
1. Go to business.google.com and create a **Google My Business** profile
2. Search term to target: *"{business_type.lower()} near {area}"* or *"{business_type.lower()} in {city}"*
3. Add your exact location pin, opening hours, and 3–5 photos of your stall
4. Ask your first 5 regular customers to leave a Google review
5. **Result**: Within 2–4 weeks you will appear in Google Maps searches in {city}

---
**📱 Step 2 – WhatsApp Business (Free)**
1. Download **WhatsApp Business** app
2. Set up your profile with business name, address ({location}), and category ({business_type})
3. Create a **product catalog** with photos and prices
4. Build a broadcast list of your regular customers
5. Send updates 2–3 times/week: today's special, new arrivals, festival offers

---
**📋 Step 3 – Free Listings (Free)**
- **Justdial.com**: List your {business_type} at {location} — free, gets you on India's #1 local search
- **Sulekha.com**: Another free listing for local businesses
- **IndiaMart** (if relevant to your business type)

{f"""---
**💰 Step 4 – Paid Options (within your {budget} budget)**
- Print a **banner** with your business name and products: ₹200–400
- Print and laminate your **UPI QR code**: ₹50
- Print **250 flyers** to distribute nearby: ₹300–500""" if not is_free else ""}

---
**🎯 Priority Actions for {business_type} in {area}:**
1. Google My Business — most impactful, completely free
2. WhatsApp Business catalog — builds loyalty with existing customers
3. Justdial listing — catches new customers searching online
4. Ask every happy customer for a Google review — 10 reviews puts you on the map

**📈 Expected Results:**
- Google listing: +20–30% new customers within 3 months
- WhatsApp catalog: +15% repeat customers
- 10 Google reviews: appears prominently in "{city}" searches""",

        "hi": f"""**{business_type} के लिए {location} में दृश्यता रणनीति**

*वर्तमान चैनल: {current_channels} | बजट: {budget}*

---
**🗺️ चरण 1 – Google पर आएं (निःशुल्क)**
1. business.google.com पर **Google My Business** प्रोफ़ाइल बनाएं
2. {location} में अपना सही पिन, समय और 3-5 फ़ोटो जोड़ें
3. 5 नियमित ग्राहकों से Google रिव्यू मांगें
4. परिणाम: 2-4 हफ्तों में {city} में Google Maps पर दिखेंगे

---
**📱 चरण 2 – WhatsApp Business (निःशुल्क)**
1. **WhatsApp Business** ऐप डाउनलोड करें
2. {business_type} के उत्पादों का कैटलॉग बनाएं
3. नियमित ग्राहकों को broadcast list में जोड़ें
4. हफ्ते में 2-3 बार अपडेट भेजें

---
**📋 चरण 3 – मुफ्त लिस्टिंग**
- **Justdial.com** पर {location} में अपना {business_type} लिस्ट करें
- **Sulekha.com** पर भी मुफ्त लिस्टिंग करें

**📈 अपेक्षित परिणाम:** Google लिस्टिंग से 3 महीनों में 20-30% नए ग्राहक""",

        "ta": f"""**{business_type} க்கான {location} இல் புலனாயம் மூலோபாயம்**

*தற்போதைய சேனல்கள்: {current_channels} | பட்ஜெட்: {budget}*

---
**🗺️ படி 1 – Google இல் பதிவு செய்யுங்கள் (இலவசம்)**
1. business.google.com இல் **Google My Business** சுயவிவரம் உருவாக்குங்கள்
2. {location} இல் உங்கள் சரியான இடம், நேரம் மற்றும் 3-5 புகைப்படங்கள் சேர்க்கவும்
3. 5 வழக்கமான வாடிக்கையாளர்களிடம் Google மதிப்பாய்வு கேளுங்கள்
4. முடிவு: 2-4 வாரங்களில் {city} Google Maps இல் தெரியும்

---
**📱 படி 2 – WhatsApp Business (இலவசம்)**
1. **WhatsApp Business** பதிவிறக்கம் செய்யுங்கள்
2. {business_type} தயாரிப்புகளுக்கான கேட்டலாக் உருவாக்குங்கள்
3. வழக்கமான வாடிக்கையாளர்களை broadcast பட்டியலில் சேர்க்கவும்

---
**📋 படி 3 – இலவச பட்டியலிடல்**
- **Justdial.com** இல் {location} இல் {business_type} பட்டியலிடவும்
- **Sulekha.com** இலும் இலவசமாக பட்டியலிடவும்

**📈 எதிர்பார்க்கப்பட்ட முடிவு:** Google பட்டியல் 3 மாதங்களில் 20-30% புதிய வாடிக்கையாளர்களை கொண்டுவரும்""",

        "mr": f"""**{business_type} साठी {location} मध्ये दृश्यमानता धोरण**

*सध्याचे चॅनेल: {current_channels} | बजेट: {budget}*

---
**🗺️ पाऊल 1 – Google वर या (विनामूल्य)**
1. business.google.com वर **Google My Business** प्रोफाइल तयार करा
2. {location} मध्ये तुमचा अचूक पिन, वेळ आणि 3-5 फोटो जोडा
3. 5 नियमित ग्राहकांकडून Google पुनरावलोकन मागा
4. परिणाम: 2-4 आठवड्यांत {city} Google Maps वर दिसाल

---
**📱 पाऊल 2 – WhatsApp Business (विनामूल्य)**
1. **WhatsApp Business** डाउनलोड करा
2. {business_type} उत्पादनांचा कॅटलॉग तयार करा
3. नियमित ग्राहकांना broadcast यादीत जोडा

---
**📋 पाऊल 3 – विनामूल्य लिस्टिंग**
- **Justdial.com** वर {location} मध्ये {business_type} नोंदवा
- **Sulekha.com** वर देखील विनामूल्य नोंदणी करा

**📈 अपेक्षित परिणाम:** Google लिस्टिंगमुळे 3 महिन्यांत 20-30% नवीन ग्राहक"""
    }
    return templates.get(lang, templates["en"])


def _demo_general(question: str, lang: str) -> str:
    """Generate a contextual answer for the Ask Anything feature."""
    q_lower = question.lower()

    # Route to topical guidance based on keywords in the question
    if any(w in q_lower for w in ["svanidhi", "loan", "mudra", "borrow", "credit", "कर्ज", "ऋण", "கடன்"]):
        topic_en = ("The best loan option for a street vendor is **PM SVANidhi**:\n\n"
                    "- Get ₹10,000 immediately with no collateral\n"
                    "- After repaying on time: ₹20,000, then ₹50,000\n"
                    "- 7% interest subsidy on timely repayment\n"
                    "- Up to ₹1,200/year cashback for digital payments\n\n"
                    "**How to apply:** Visit www.pmsvanidhi.mohua.gov.in or your nearest municipality office.\n"
                    "**Documents:** Aadhaar card + mobile number is enough to start.")
    elif any(w in q_lower for w in ["upi", "qr", "payment", "digital", "paytm", "phonep", "gpay", "bhim"]):
        topic_en = ("**Setting up UPI payments at your stall:**\n\n"
                    "1. Download the **BHIM app** (free, government app)\n"
                    "2. Register with your bank-linked mobile number\n"
                    "3. Create your UPI ID (e.g. yourname@upi)\n"
                    "4. Generate a QR code and print it at your stall\n\n"
                    "**Benefits:**\n"
                    "- Zero fees for UPI transactions\n"
                    "- Earn ₹1,200/year cashback under PM SVANidhi\n"
                    "- Transaction history helps in getting bank loans\n\n"
                    "**Helpline:** NPCI / BHIM – 1800-120-1740 (Toll-free)")
    elif any(w in q_lower for w in ["price", "pricing", "cost", "profit", "margin", "charge", "rate", "मूल्य", "விலை", "किंमत"]):
        topic_en = ("**Pricing your products correctly:**\n\n"
                    "Use this simple formula:\n\n"
                    "| Step | Action |\n|---|---|\n"
                    "| 1 | Add up ALL costs: raw material + gas + packaging + transport |\n"
                    "| 2 | Multiply total cost × 1.4 for a 40% profit margin |\n"
                    "| 3 | Check if this is competitive with nearby stalls |\n"
                    "| 4 | If too high, find ways to reduce costs, not reduce price |\n\n"
                    "**Bundle pricing tip:** Sell 2–3 items together at a slight discount — "
                    "customers feel they get value and you increase your average sale amount.\n\n"
                    "Use the **Smart Pricing** feature in this app for detailed calculations.")
    elif any(w in q_lower for w in ["customer", "market", "adverti", "promote", "whatsapp", "social", "ग्राहक", "வாடிக்கை", "ग्राहक"]):
        topic_en = ("**Getting more customers for your business:**\n\n"
                    "**Free methods that work best:**\n"
                    "1. **Google My Business** – Get found in 'near me' searches (free, 10 min setup)\n"
                    "2. **WhatsApp Business** – Send weekly specials to your customer list\n"
                    "3. **Ask for Google reviews** – 10 reviews puts you on the map\n"
                    "4. **Justdial listing** – India's #1 local search, 100% free\n\n"
                    "**Word of mouth (most powerful):**\n"
                    "- Give slightly more than expected (extra chutney, free sample)\n"
                    "- Remember your customers' names and preferences\n"
                    "- Handle complaints quickly — a resolved complaint creates a loyal customer")
    elif any(w in q_lower for w in ["fssai", "license", "register", "legal", "certificate", "लाइसेंस", "உரிமம்", "परवाना"]):
        topic_en = ("**Legal registrations for street vendors:**\n\n"
                    "**Certificate of Vending** (most important):\n"
                    "- Apply at your local municipality (Urban Local Body)\n"
                    "- Protects your right to operate at your location\n"
                    "- Required for PM SVANidhi loan\n\n"
                    "**FSSAI Registration** (food vendors):\n"
                    "- Basic registration: Only ₹100/year\n"
                    "- Register at foscos.fssai.gov.in\n"
                    "- Required by law for all food businesses\n"
                    "- Builds customer trust significantly\n\n"
                    "**GST** (optional for most street vendors):\n"
                    "- Required only if annual turnover exceeds ₹40 lakhs\n"
                    "- Composition scheme (1% tax) available for vendors below ₹1.5 crore")
    elif any(w in q_lower for w in ["account", "record", "book", "ledger", "khata", "khatabook", "okcredi"]):
        topic_en = ("**Keeping accounts for your business:**\n\n"
                    "**Daily register (notebook method):**\n"
                    "Write these every day:\n"
                    "- Opening cash balance\n"
                    "- Total sales for the day\n"
                    "- Expenses (raw material, transport, etc.)\n"
                    "- Closing cash balance\n"
                    "- Net profit = Sales − Expenses\n\n"
                    "**Free apps that make it easy:**\n"
                    "- **OkCredit** – Track credit given to customers\n"
                    "- **Khatabook** – Digital ledger, works offline\n"
                    "- **Vyapar** – Full accounting (basic version free)\n\n"
                    "**Why it matters:** Transaction history is required for MUDRA and SVANidhi loans.")
    else:
        topic_en = (f"Here is some guidance related to your question:\n\n"
                    f"*\"{question}\"*\n\n"
                    "As a street vendor, the most impactful things you can do right now are:\n\n"
                    "1. **Get a PM SVANidhi loan** (₹10,000 with no collateral) if you need working capital\n"
                    "2. **Set up UPI payments** at your stall to earn ₹1,200/year cashback\n"
                    "3. **Register on Google My Business** to get found by nearby customers\n"
                    "4. **Get your Certificate of Vending** from your municipality for legal protection\n\n"
                    "Use the specific features in this app (Government Schemes, Smart Pricing, "
                    "Business Visibility) for detailed, personalised guidance on each of these topics.")

    multilingual = {
        "en": f"**Answer to: *{question}***\n\n{topic_en}",
        "hi": f"**आपके प्रश्न का उत्तर: *{question}***\n\n{topic_en}\n\n*(अधिक जानकारी के लिए इस ऐप की सरकारी योजनाएं, स्मार्ट मूल्य और व्यवसाय दृश्यता सुविधाओं का उपयोग करें।)*",
        "ta": f"**உங்கள் கேள்விக்கு பதில்: *{question}***\n\n{topic_en}\n\n*(மேலும் தகவலுக்கு இந்த ஆப்பின் அரசு திட்டங்கள், ஸ்மார்ட் விலை மற்றும் வணிக புலனாயம் அம்சங்களை பயன்படுத்துங்கள்।)*",
        "mr": f"**तुमच्या प्रश्नाचे उत्तर: *{question}***\n\n{topic_en}\n\n*(अधिक माहितीसाठी या अॅपच्या सरकारी योजना, स्मार्ट किंमत आणि व्यवसाय दृश्यमानता वैशिष्ट्ये वापरा।)*"
    }
    return multilingual.get(lang, multilingual["en"])


# ---------------------------------------------------------------------------
# RAG-enhanced prompt builder
# ---------------------------------------------------------------------------

LANGUAGE_INSTRUCTIONS = {
    "en": "Respond in clear, simple English suitable for a street vendor.",
    "hi": "हिंदी में जवाब दें। सरल और स्पष्ट भाषा का उपयोग करें।",
    "ta": "தமிழில் பதில் அளிக்கவும். எளிய மற்றும் தெளிவான மொழியைப் பயன்படுத்துங்கள்.",
    "mr": "मराठीत उत्तर द्या. सोप्या आणि स्पष्ट भाषेत लिहा."
}

SYSTEM_PROMPT = (
    "You are StreetSmart AI, a helpful assistant for Indian street vendors. "
    "You help small vendors with business advice, government schemes, pricing, "
    "marketing, and digital payments. Always give practical, actionable advice. "
    "Be friendly, encouraging, and culturally aware. Keep answers concise and easy to understand."
)


def build_rag_prompt(user_query: str, feature: str, lang: str = "en",
                     extra_context: str = "") -> str:
    """Build a complete prompt for IBM Granite with RAG context."""
    lang_instruction = LANGUAGE_INSTRUCTIONS.get(lang, LANGUAGE_INSTRUCTIONS["en"])

    # Retrieve relevant context from knowledge base
    kb_context = retrieve_context(user_query)

    context_block = ""
    if kb_context:
        context_block = (
            f"\n\n[RELEVANT KNOWLEDGE BASE CONTEXT]\n{kb_context[:2000]}\n"
            "[END CONTEXT]\n"
        )
    if extra_context:
        context_block += f"\n[USER PROVIDED CONTEXT]\n{extra_context}\n"

    prompt = (
        f"<|system|>\n{SYSTEM_PROMPT}\n"
        f"{lang_instruction}\n"
        f"{context_block}"
        f"<|user|>\n{user_query}\n"
        f"<|assistant|>\n"
    )
    return prompt


# ---------------------------------------------------------------------------
# Public API – one function per feature
# ---------------------------------------------------------------------------

def generate_business_profile(
    vendor_name: str,
    business_type: str,
    location: str,
    products: str,
    years: str,
    usp: str,
    lang: str = "en"
) -> tuple[str, bool]:
    """
    Generate a professional business profile.
    Returns (text, is_demo) tuple.
    """
    query = (
        f"Create a professional business profile for {vendor_name}, "
        f"a {business_type} vendor located at {location}. "
        f"They sell {products}. They have been in business for {years}. "
        f"Their unique selling point is: {usp}. "
        f"Include: business description, what they offer, operating hours suggestion, "
        f"contact/payment info placeholder, and a tagline."
    )

    if is_ibm_configured():
        prompt = build_rag_prompt(query, "business_profile", lang)
        result = generate_with_ibm(prompt)
        if result and not result.startswith("[IBM"):
            return result, False

    return _demo_business_profile(vendor_name, business_type, location, products, years, usp, lang), True


def suggest_pricing(
    product_name: str,
    raw_cost: float,
    overhead_cost: float,
    competitor_price: float,
    business_type: str,
    lang: str = "en"
) -> tuple[str, bool]:
    """Suggest smart pricing strategy."""
    query = (
        f"Suggest smart pricing for a {business_type} vendor selling {product_name}. "
        f"Raw material cost per unit: ₹{raw_cost:.0f}. "
        f"Overhead per unit: ₹{overhead_cost:.0f}. "
        f"Total cost: ₹{raw_cost + overhead_cost:.0f}. "
        f"Competitor price: ₹{competitor_price:.0f}. "
        f"Provide: recommended selling price, profit margin, bundle pricing ideas, "
        f"and tips to increase revenue without losing customers."
    )

    if is_ibm_configured():
        prompt = build_rag_prompt(query, "pricing", lang)
        result = generate_with_ibm(prompt)
        if result and not result.startswith("[IBM"):
            return result, False

    return _demo_pricing(product_name, raw_cost, overhead_cost, competitor_price, business_type, lang), True


def generate_marketing_content(
    business_name: str,
    business_type: str,
    products: str,
    target_audience: str,
    occasion: str,
    lang: str = "en"
) -> tuple[str, bool]:
    """Generate marketing content."""
    query = (
        f"Create marketing content for {business_name}, a {business_type} vendor "
        f"selling {products}. Target audience: {target_audience}. "
        f"Occasion/purpose: {occasion}. "
        f"Generate: a WhatsApp status message, a daily special announcement, "
        f"a festival/promotional post, a customer appreciation message, and relevant hashtags."
    )

    if is_ibm_configured():
        prompt = build_rag_prompt(query, "marketing", lang)
        result = generate_with_ibm(prompt)
        if result and not result.startswith("[IBM"):
            return result, False

    return _demo_marketing(business_name, business_type, products, target_audience, occasion, lang), True


def get_scheme_info(query_text: str, state: str = "General", lang: str = "en") -> tuple[str, bool]:
    """Retrieve and explain government schemes using RAG."""
    query = (
        f"What government schemes and financial assistance are available for street vendors "
        f"in {state}? "
        f"Specific question: {query_text}. "
        f"Explain the most relevant schemes with eligibility, benefits, how to apply, "
        f"and required documents. Be specific and practical."
    )

    if is_ibm_configured():
        prompt = build_rag_prompt(query, "schemes", lang)
        result = generate_with_ibm(prompt)
        if result and not result.startswith("[IBM"):
            return result, False

    return _demo_schemes(query_text, state, lang), True


def get_visibility_suggestions(
    business_type: str,
    location: str,
    current_channels: str,
    budget: str,
    lang: str = "en"
) -> tuple[str, bool]:
    """Generate local business visibility suggestions."""
    query = (
        f"How can a {business_type} vendor in {location} increase local visibility and attract more customers? "
        f"Current marketing channels: {current_channels}. "
        f"Budget for marketing: {budget}. "
        f"Provide specific, actionable suggestions for digital visibility, physical presence, "
        f"community engagement, and expected results."
    )

    if is_ibm_configured():
        prompt = build_rag_prompt(query, "visibility", lang)
        result = generate_with_ibm(prompt)
        if result and not result.startswith("[IBM"):
            return result, False

    return _demo_visibility(business_type, location, current_channels, budget, lang), True


def answer_general_question(question: str, lang: str = "en") -> tuple[str, bool]:
    """Answer a general business question using RAG."""
    if is_ibm_configured():
        prompt = build_rag_prompt(question, "general", lang)
        result = generate_with_ibm(prompt)
        if result and not result.startswith("[IBM"):
            return result, False

    return _demo_general(question, lang), True
