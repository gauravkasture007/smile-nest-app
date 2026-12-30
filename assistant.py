"""Clinic FAQ assistant with optional AI provider fallback."""
import hashlib
import os, re
from difflib import SequenceMatcher
import requests

FACTS = ("Consultation Rs 300; cleaning Rs 1200; filling from Rs 1000; root canal from Rs 4500. "
         "Monday-Saturday 10am-8pm, Sunday 10am-1pm. UPI, card, cash. No home visits. Phone +91 00000 00000 (dummy).")
SAFETY = [  # always answered by fixed rules, never by AI
    (r"swell|swollen|fever|bleed|severe|unbearable|emergency", "This may be urgent. Go to a hospital emergency department now."),
    (r"refund|charged|complain|discount|promo", "I can't promise refunds or discounts. Please use the complaint form below. Never share card numbers, OTP or PIN."),
]
CLINIC_FAQ = {
    "cleaning_cost": {
        "keywords": ["cleaning", "scaling", "polishing", "plaque"],
        "answer": "Routine dental cleaning (scaling & polishing) starts at ₹1,200 and takes about 30–45 minutes."
    },
    "location": {
        "keywords": ["address", "location", "located", "where", "directions"],
        "answer": "Smile Nest is a made-up demo clinic in Pune; no real street address is available."
    },
    "hours_location": {
        "keywords": ["timing", "hours", "open", "sunday", "walk-in", "walk in"],
        "answer": "Smile Nest Dental Clinic is open Monday–Saturday, 10:00 AM to 8:00 PM, and Sunday, 10:00 AM to 1:00 PM. Walk-ins are welcome, or you can book ahead."
    },
    "root_canal": {
        "keywords": ["root canal", "rct"],
        "answer": "Root canal treatment typically starts around ₹4,500–₹7,000 depending on the tooth. We recommend an X-ray consultation first."
    },
    "tooth_pain": {
        "keywords": ["tooth pain", "toothache", "throbbing", "sensitive tooth", "sensitive teeth"],
        "answer": "Tooth pain or sensitivity can have different causes. A consultation costs ₹300; please contact the clinic to arrange an assessment. For severe pain, swelling, fever, or bleeding, seek urgent medical care."
    },
    "emergency": {
        "keywords": ["emergency", "bleeding", "swelling", "broken tooth", "urgent"],
        "answer": "For severe pain, swelling, or a broken tooth, please call our front desk immediately so we can slot you in for a same-day urgent visit."
    },
    "consultation_cost": {
        "keywords": ["consultation", "consult", "checkup", "check-up"],
        "answer": "A consultation costs ₹300."
    },
    "filling_cost": {
        "keywords": ["filling", "fillings", "cavity filling"],
        "answer": "Fillings start from ₹1,000."
    },
    "payment_methods": {
        "keywords": ["payment", "pay", "upi", "card", "cash"],
        "answer": "We accept UPI, card and cash."
    },
    "home_visits": {
        "keywords": ["home visit", "home service", "at home"],
        "answer": "We don't offer home visits."
    },
    "booking": {
        "keywords": ["book", "appointment", "schedule", "slot", "visit"],
        "answer": "You can share your preferred day and time here, or call our clinic desk to confirm an appointment slot."
    },
    "contact": {
        "keywords": ["phone", "contact", "whatsapp", "call"],
        "answer": "+91 00000 00000 is a dummy demo number, not a real clinic contact."
    },
    "other_services": {
        "keywords": ["implant", "implants", "brace", "braces", "whitening", "crown", "crowns",
                     "extraction", "wisdom tooth", "wisdom teeth", "x-ray", "xray", "insurance"],
        "answer": "Please ask the clinic team whether that service is available and what it would cost."
    }
}
ANSWERS = [
    (r"implant|brace|whiten|crown|extract|x-?ray", "I don't know that. Please ask the clinic team."),
    (r"sunday|hour|open|timing", "Monday to Saturday 10 am to 8 pm, Sunday 10 am to 1 pm."),
    (r"clean", "Cleaning costs ₹1,200."),
    (r"root ?canal", "Root canal starts from ₹4,500."),
    (r"fill", "Fillings start from ₹1,000."),
    (r"consult", "Consultation costs ₹300."),
    (r"price|cost|service|treatment", "Consultation ₹300, cleaning ₹1,200, filling from ₹1,000, root canal from ₹4,500."),
    (r"pay|upi|card|cash", "We accept UPI, card and cash."),
    (r"home", "We don't offer home visits."),
    (r"phone|contact|whatsapp", "+91 00000 00000 (a dummy demo number)."),
]
UNKNOWN_REPLIES = (
    "Thanks for asking. I don’t have reliable information about that yet; the Smile Nest team can help with the details.",
    "That’s a good question. I can’t confirm it from the information I have, so please check with the clinic team.",
    "I’m sorry, I don’t have a verified answer for this one. The clinic team can confirm it for you.",
    "Thanks for checking with us. I don’t want to guess; please ask the clinic team for an accurate answer.",
)
UNKNOWN = UNKNOWN_REPLIES[0]


def _unknown_reply(message):
    normalized = " ".join(message.casefold().split())
    index = int.from_bytes(hashlib.sha256(normalized.encode("utf-8")).digest()[:4], "big")
    return UNKNOWN_REPLIES[index % len(UNKNOWN_REPLIES)]

def match(table, text):
    return next((a for p, a in table if re.search(r"\b(" + p + ")", text.lower())), None)

def _tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())

def _word_matches(word, candidate):
    if word == candidate:
        return True
    if min(len(word), len(candidate)) >= 4 and abs(len(word) - len(candidate)) <= 2 and (
        word.startswith(candidate) or candidate.startswith(word)
    ):
        return True
    return min(len(word), len(candidate)) >= 5 and SequenceMatcher(None, word, candidate).ratio() >= 0.82

def _keyword_matches(text_tokens, keyword):
    keyword_tokens = _tokens(keyword)
    if not keyword_tokens or len(keyword_tokens) > len(text_tokens):
        return False
    for start in range(len(text_tokens) - len(keyword_tokens) + 1):
        if all(_word_matches(word, text_tokens[start + offset])
               for offset, word in enumerate(keyword_tokens)):
            return True
    return False

def get_builtin_reply(user_message: str) -> str | None:
    text_tokens = _tokens(user_message)
    for intent in CLINIC_FAQ.values():
        if any(_keyword_matches(text_tokens, keyword) for keyword in intent["keywords"]):
            return intent["answer"]
    return None

# name: (API address, key variable, default model). Add a line to add a provider.
PROVIDERS = {
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "gemini-3.1-flash-lite"),
    "claude": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", "claude-haiku-5-5"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", ""),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", ""),
    "ollama": ("http://localhost:11434/v1", None, ""),
}

def available():
    """Providers that are set up, in the order they are tried."""
    found = {}
    for name, (url, key_var, default) in PROVIDERS.items():
        key = os.getenv(key_var) if key_var else "none"
        model = os.getenv(name.upper() + "_MODEL", default)
        if key and model:
            found[name] = (url, key, model)
    return found

def reply(message, choice="auto", history=()):
    """Returns (answer, who answered)."""
    fixed = match(SAFETY, message)
    if fixed:
        return fixed, "safety rule"
    safety_keywords = (
        (["swelling", "swollen", "fever", "bleeding", "severe", "unbearable", "emergency"],
         SAFETY[0][1]),
        (["refund", "charged", "complain", "discount", "promo"], SAFETY[1][1]),
    )
    text_tokens = _tokens(message)
    for keywords, answer in safety_keywords:
        if any(_keyword_matches(text_tokens, keyword) for keyword in keywords):
            return answer, "safety rule"
    known = get_builtin_reply(message)
    if known:
        return known, "built-in answers"
    known = match(ANSWERS, message)
    if known:
        return known, "built-in answers"
    setup = available()
    order = sorted(setup, key=lambda n: n != choice)  # chosen one first
    system = "You are a dental clinic assistant. Answer in 1-2 sentences using only these facts; otherwise say you don't know. Facts: " + FACTS
    for name in order:
        url, key, model = setup[name]
        try:
            if name == "claude":
                r = requests.post(url + "/messages", timeout=20,
                    headers={"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
                    json={"model": model, "max_tokens": 200, "system": system,
                          "messages": [*history, {"role": "user", "content": message}]})
            else:
                r = requests.post(url + "/chat/completions", timeout=20, headers={"Authorization": "Bearer " + key},
                    json={"model": model, "messages": [{"role": "system", "content": system}, *history, {"role": "user", "content": message}]})
            r.raise_for_status()
            data = r.json()
            if name == "claude":
                content = data.get("content", [])
                answer = content[0].get("text", "").strip() if content and isinstance(content[0], dict) else ""
            else:
                choices = data.get("choices", [])
                answer = choices[0].get("message", {}).get("content", "").strip() if choices else ""
            if answer:
                return answer, name
            print(name, "failed: provider returned no answer")
        except Exception as e:
            print(name, "failed:", type(e).__name__, e)
    return _unknown_reply(message), "built-in answers"
