import sys
from pathlib import Path

root_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(root_dir))

import streamlit as st
import pandas as pd
import requests
import re
import html as html_lib
from datetime import datetime

from dashboard.utils.api_client import get_articles
from dashboard.utils.translate_article import translate_text

st.set_page_config(page_title="Regional News", page_icon="🗺️", layout="wide")
st.title("🗺️ Regional News")
st.caption("Indian regional news with translation and text-to-speech")

LANGUAGES = {"English": "en", "Hindi": "hi", "Gujarati": "gu", "Marathi": "mr", "Tamil": "ta", "Telugu": "te", "Kannada": "kn", "Malayalam": "ml", "Bengali": "bn", "Punjabi": "pa", "Odia": "or"}
INDIAN_STATES = ["India", "Gujarat", "Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Kerala", "Telangana", "Andhra Pradesh", "West Bengal", "Uttar Pradesh", "Punjab", "Rajasthan", "Assam", "Bihar", "Odisha", "Haryana", "Madhya Pradesh", "Chhattisgarh", "Goa", "Jharkhand", "Himachal Pradesh", "Meghalaya", "Manipur", "Mizoram", "Nagaland", "Sikkim", "Tripura", "Uttarakhand", "Jammu & Kashmir", "Ladakh"]

if "selected_region" not in st.session_state: st.session_state.selected_region = "India"
if "language" not in st.session_state: st.session_state.language = "English"
if "page" not in st.session_state: st.session_state.page = 1

# Helper to clean raw HTML from summaries
def clean_html(text):
    if text is None: return ""
    text = re.sub(r"<[^>]+>", " ", str(text))
    return html_lib.unescape(re.sub(r"\s+", " ", text).strip())

with st.sidebar:
    st.header("🗺️ Region")
    try: region_index = INDIAN_STATES.index(st.session_state.selected_region)
    except ValueError: region_index = INDIAN_STATES.index("India")
    
    selected_region = st.selectbox("Select Region", INDIAN_STATES, index=region_index)
    st.session_state.selected_region = selected_region

    st.divider()
    st.header("🌐 Translation")
    language = st.selectbox("Language", list(LANGUAGES.keys()), index=list(LANGUAGES.keys()).index(st.session_state.language))
    st.session_state.language = language

    st.divider()
    if st.button("📥 Fetch Latest News", use_container_width=True):
        with st.spinner("Fetching latest news..."):
            try:
                response = requests.post("http://127.0.0.1:8000/ingest", timeout=120)
                if response.status_code == 200:
                    st.success(f"Added {response.json().get('added',0)} new articles.")
                    st.cache_data.clear()
                    st.rerun()
                else: st.error("Backend returned an error.")
            except Exception as e: st.error(str(e))

with st.spinner("Loading articles..."):
    articles = get_articles()

if not articles:
    st.warning("No articles found.")
    st.stop()

search_text = st.text_input("🔍 Search articles", placeholder="Search title or summary...")

filtered = []
for article in articles:
    region = article.get("region", "World")
    if selected_region != "India":
        if region != selected_region: continue
    else:
        if region == "World": continue
    if search_text:
        text = (article.get("title", "") + " " + article.get("summary", "")).lower()
        if search_text.lower() not in text: continue
    filtered.append(article)

filtered = sorted(filtered, key=lambda x: x.get("published", ""), reverse=True)

# ==========================================
# UPDATED METRICS SECTION (Removed Sentiment)
# ==========================================
st.divider()
c1, c2, c3 = st.columns([1, 1, 2]) # Adjusted columns for a cleaner look
c1.metric("📰 Total Articles", len(filtered))
st.divider()
# ==========================================

PAGE_SIZE = 10
total_pages = max(1, (len(filtered) + PAGE_SIZE - 1) // PAGE_SIZE)
st.session_state.page = min(st.session_state.page, total_pages)
st.session_state.page = max(1, st.session_state.page)
start = (st.session_state.page - 1) * PAGE_SIZE
end = start + PAGE_SIZE
page_articles = filtered[start:end]

st.caption(f"Showing {len(page_articles)} of {len(filtered)} articles")
st.divider()

lang_code = LANGUAGES[st.session_state.language]

for i, article in enumerate(page_articles):
    article_id = article.get("id", i)
    
    # Clean titles and summaries to remove HTML tags
    title = clean_html(article.get("title", "No Title"))
    summary = clean_html(article.get("summary", "")) or "No summary available."
    source = clean_html(article.get("source", "Unknown"))
    link = article.get("link", "#")
    region = clean_html(article.get("region", "World"))
    published = article.get("published", "")

    try: date_str = datetime.fromisoformat(str(published).replace("Z", "+00:00")).strftime("%d %b %Y %I:%M %p")
    except: date_str = "Unknown"

    with st.container(border=True):
        st.subheader(title)
        
        cols = st.columns([4, 1])
        
        with cols[0]:
            st.caption(f"📅 {date_str} | 📰 {source}")
            st.write(summary)
            
        with cols[1]:
            st.markdown(f"**🌍 Region:** {region}")

        st.write("---")
        
        btn1, btn2, btn3 = st.columns(3)

        with btn1:
            if st.button("🌐 Translate", key=f"tr_{article_id}", use_container_width=True):
                with st.spinner("Translating..."):
                    translated_title = translate_text(title, lang_code)
                    translated_summary = translate_text(summary, lang_code)
                    st.success(f"Translated to {st.session_state.language}")
                    st.markdown("### 📝 Title")
                    st.write(translated_title)
                    st.markdown("### 📄 Summary")
                    st.write(translated_summary)

        with btn2:
            if st.button("🔊 Listen", key=f"audio_{article_id}", use_container_width=True):
                audio_url = f"http://127.0.0.1:8000/audio/{article_id}?lang={lang_code}"
                st.audio(audio_url)

        with btn3:
            st.link_button("🔗 Read Full Article", link, use_container_width=True)

    st.divider()

st.divider()
left, center, right = st.columns([1, 2, 1])
with left:
    if st.session_state.page > 1:
        if st.button("⬅ Previous", use_container_width=True):
            st.session_state.page -= 1
            st.rerun()
with center:
    st.markdown(f'<div style="text-align:center;font-size:18px;font-weight:bold;padding-top:8px;">Page {st.session_state.page} of {total_pages}</div>', unsafe_allow_html=True)
with right:
    if st.session_state.page < total_pages:
        if st.button("Next ➡", use_container_width=True):
            st.session_state.page += 1
            st.rerun()

st.divider()
st.caption(f"Showing **{len(page_articles)}** articles on this page. Total matching: **{len(filtered)}**. Total in database: **{len(articles)}**.")