import requests
import streamlit as st
from deep_translator import GoogleTranslator

BASE_URL = "http://127.0.0.1:8000"

REGION_LANGUAGE_MAP = {
    "Gujarat": "gu", "India": "hi", "World": "en", "Maharashtra": "mr",
    "Tamil Nadu": "ta", "Kerala": "ml", "Karnataka": "kn", "Telangana": "te",
    "West Bengal": "bn", "Punjab": "pa", "Rajasthan": "hi", "Bihar": "hi",
    "Uttar Pradesh": "hi", "Andhra Pradesh": "te", "Delhi": "hi", "Haryana": "hi",
}

_translation_cache = {}

def get_language_for_region(region):
    return REGION_LANGUAGE_MAP.get(region, 'en')

def translate_text(text, target_lang, src_lang='en'):
    if not text or not text.strip() or target_lang == 'en':
        return text
    cache_key = f"{text[:50]}_{target_lang}"
    if cache_key in _translation_cache:
        return _translation_cache[cache_key]
    try:
        translator = GoogleTranslator(source='en', target=target_lang)
        translated = translator.translate(text)
        _translation_cache[cache_key] = translated
        return translated
    except Exception as e:
        print(f"Translation error: {e}")
        return text

def get_articles(limit=2000):
    try:
        resp = requests.get(f"{BASE_URL}/articles?limit={limit}", timeout=30)
        if resp.status_code == 200:
            return resp.json()
        return []
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend at 127.0.0.1:8000")
        return []
    except:
        return []

def search(query, region=None):
    try:
        params = {"q": query}
        if region and region != "All Regions":
            params["region"] = region

        resp = requests.get(f"{BASE_URL}/search", params=params, timeout=30)
        if resp.status_code != 200:
            st.warning(f"⚠️ Backend returned status {resp.status_code}: {resp.text}")
            return {"results": [], "ai_summary": ""}
        return resp.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend. Run `python run.py` first.")
        return {"results": [], "ai_summary": ""}
    except Exception as e:
        st.error(f"❌ Unexpected error: {e}")
        return {"results": [], "ai_summary": ""}

def semantic_search(query, region=None):
    try:
        params = {"q": query}
        if region and region != "All Regions":
            params["region"] = region
        resp = requests.get(f"{BASE_URL}/semantic-search", params=params)
        if resp.status_code != 200:
            return []
        return resp.json().get("results", [])
    except:
        return []

def ask(question, history=None):
    try:
        payload = {"question": question}
        if history:
            payload["history"] = history
        resp = requests.post(f"{BASE_URL}/ask", json=payload, timeout=60)
        if resp.status_code == 200:
            return resp.json()
        return {"answer": "Error: " + str(resp.status_code), "sources": []}
    except Exception as e:
        return {"answer": "API Error: " + str(e), "sources": []}

# ==========================================
# KNOWLEDGE GRAPH FUNCTIONS (Added back)
# ==========================================
def get_graph():
    try:
        resp = requests.get(f"{BASE_URL}/graph")
        if resp.status_code == 200:
            return resp.json()
        return {"nodes": [], "links": []}
    except:
        return {"nodes": [], "links": []}

def get_entity_connections(entity):
    try:
        resp = requests.get(f"{BASE_URL}/graph/entity/{entity}")
        if resp.status_code == 200:
            return resp.json().get("connections", [])
        return []
    except:
        return []

def debug_search(query, region=None):
    try:
        params = {"q": query}
        if region and region != "All Regions":
            params["region"] = region

        resp = requests.get(f"{BASE_URL}/search", params=params)
        return {
            "status_code": resp.status_code,
            "text": resp.text,
            "json": resp.json() if resp.status_code == 200 else None
        }
    except Exception as e:
        return {"status_code": -1, "text": str(e), "json": None}