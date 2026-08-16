import sys
from pathlib import Path

# --- FIX 1: Add project root to sys.path ---
root_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(root_dir))
# -----------------------------------------

import streamlit as st
import pandas as pd
import requests
from datetime import datetime

from dashboard.utils.api_client import get_articles
from dashboard.utils.translate_article import translate_text

st.set_page_config(
    page_title="Regional News",
    page_icon="🗺️",
    layout="wide"
)

st.title("🗺️ Regional News")
st.caption("Indian regional news with translation and text-to-speech")

# ----------------------------
# Supported Languages
# ----------------------------

LANGUAGES = {
    "English": "en",
    "Hindi": "hi",
    "Gujarati": "gu",
    "Marathi": "mr",
    "Tamil": "ta",
    "Telugu": "te",
    "Kannada": "kn",
    "Malayalam": "ml",
    "Bengali": "bn",
    "Punjabi": "pa",
    "Odia": "or"
}

# ----------------------------
# Indian States
# ----------------------------

INDIAN_STATES = [
    "India",
    "Gujarat",
    "Maharashtra",
    "Delhi",
    "Karnataka",
    "Tamil Nadu",
    "Kerala",
    "Telangana",
    "Andhra Pradesh",
    "West Bengal",
    "Uttar Pradesh",
    "Punjab",
    "Rajasthan",
    "Assam",
    "Bihar",
    "Odisha",
    "Haryana",
    "Madhya Pradesh",
    "Chhattisgarh",
    "Goa",
    "Jharkhand",
    "Himachal Pradesh",
    "Meghalaya",
    "Manipur",
    "Mizoram",
    "Nagaland",
    "Sikkim",
    "Tripura",
    "Uttarakhand",
    "Jammu & Kashmir",
    "Ladakh",
]

# ----------------------------
# Session State
# ----------------------------

if "selected_region" not in st.session_state:
    st.session_state.selected_region = "India"

if "language" not in st.session_state:
    st.session_state.language = "English"

# ----------------------------
# Sidebar
# ----------------------------

with st.sidebar:

    st.header("🗺️ Region")

    # --- FIX 2: Safe index; fallback to "India" if invalid ---
    try:
        region_index = INDIAN_STATES.index(st.session_state.selected_region)
    except ValueError:
        region_index = INDIAN_STATES.index("India")
        st.session_state.selected_region = "India"

    selected_region = st.selectbox(
        "Select Region",
        INDIAN_STATES,
        index=region_index
    )

    st.session_state.selected_region = selected_region

    st.divider()

    st.header("🌐 Translation")

    language = st.selectbox(
        "Language",
        list(LANGUAGES.keys()),
        index=list(LANGUAGES.keys()).index(
            st.session_state.language
        )
    )

    st.session_state.language = language

    st.divider()

    if st.button(
        "📥 Fetch Latest News",
        use_container_width=True
    ):

        with st.spinner("Fetching latest news..."):

            try:

                response = requests.post(
                    "http://127.0.0.1:8000/ingest",
                    timeout=120
                )

                if response.status_code == 200:

                    data = response.json()

                    st.success(
                        f"Added {data.get('added',0)} new articles."
                    )

                    st.cache_data.clear()

                    st.rerun()

                else:

                    st.error("Backend returned an error.")

            except Exception as e:

                st.error(str(e))

# ----------------------------
# Load Articles
# ----------------------------

with st.spinner("Loading articles..."):

    articles = get_articles()

if not articles:

    st.warning("No articles found.")

    st.stop()

# ----------------------------------------------------
# Search
# ----------------------------------------------------

search_text = st.text_input(
    "🔍 Search articles",
    placeholder="Search title or summary..."
)

# ----------------------------------------------------
# Filter by Region
# ----------------------------------------------------

selected_region = st.session_state.selected_region

filtered = []

for article in articles:

    region = article.get("region", "World")

    if selected_region != "India":

        if region != selected_region:
            continue

    else:
        # India shows all Indian news except World
        if region == "World":
            continue

    if search_text:

        text = (
            article.get("title", "")
            + " "
            + article.get("summary", "")
        ).lower()

        if search_text.lower() not in text:
            continue

    filtered.append(article)

# ----------------------------------------------------
# Latest First
# ----------------------------------------------------

filtered = sorted(
    filtered,
    key=lambda x: x.get("published", ""),
    reverse=True
)

# ----------------------------------------------------
# Statistics
# ----------------------------------------------------

st.divider()

c1, c2, c3, c4 = st.columns(4)

positive = len(
    [a for a in filtered if a.get("sentiment") == "Positive"]
)

negative = len(
    [a for a in filtered if a.get("sentiment") == "Negative"]
)

neutral = len(filtered) - positive - negative

c1.metric("📰 Articles", len(filtered))
c2.metric("😊 Positive", positive)
c3.metric("😟 Negative", negative)
c4.metric("😐 Neutral", neutral)

st.divider()

# ----------------------------------------------------
# Region Distribution
# ----------------------------------------------------

with st.expander("📊 Articles by Region", expanded=False):

    region_counts = {}

    for article in articles:

        region = article.get("region", "World")

        region_counts[region] = (
            region_counts.get(region, 0) + 1
        )

    region_counts = dict(
        sorted(
            region_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
    )

    for region, count in region_counts.items():

        st.write(f"**{region}** — {count}")

# ----------------------------------------------------
# Pagination
# ----------------------------------------------------

PAGE_SIZE = 10

total_pages = max(
    1,
    (len(filtered) + PAGE_SIZE - 1) // PAGE_SIZE
)

if "page" not in st.session_state:
    st.session_state.page = 1

st.session_state.page = min(
    st.session_state.page,
    total_pages
)

st.session_state.page = max(
    1,
    st.session_state.page
)

start = (st.session_state.page - 1) * PAGE_SIZE
end = start + PAGE_SIZE

page_articles = filtered[start:end]

st.caption(
    f"Showing {len(page_articles)} of {len(filtered)} articles"
)

st.divider()

# ----------------------------------------------------
# Display Articles
# ----------------------------------------------------

lang_code = LANGUAGES[st.session_state.language]

for i, article in enumerate(page_articles):

    article_id = article.get("id", i)

    title = article.get("title", "No Title")
    summary = article.get("summary", "") or "No summary available."
    source = article.get("source", "Unknown")
    link = article.get("link", "#")
    region = article.get("region", "World")
    sentiment = article.get("sentiment", "Neutral")
    score = article.get("sentiment_score", 0.0)
    published = article.get("published", "")

    try:
        dt = datetime.fromisoformat(
            str(published).replace("Z", "+00:00")
        )
        date_str = dt.strftime("%d %b %Y %I:%M %p")
    except:
        date_str = "Unknown"

    if sentiment == "Positive":
        badge = "😊 Positive"
        color = "green"
    elif sentiment == "Negative":
        badge = "😟 Negative"
        color = "red"
    else:
        badge = "😐 Neutral"
        color = "orange"

    with st.container(border=True):

        st.subheader(title)

        cols = st.columns([2,1])

        with cols[0]:

            st.caption(
                f"📅 {date_str} | 📰 {source}"
            )

            st.write(summary)

        with cols[1]:

            st.markdown(
                f"**🌍 Region:** {region}"
            )

            st.markdown(
                f":{color}[{badge}]"
            )

            st.write(
                f"Score: {round(score,2)}"
            )

        btn1, btn2, btn3 = st.columns(3)

        # ----------------------------------------
        # Translate
        # ----------------------------------------

        with btn1:

            if st.button(
                "🌐 Translate",
                key=f"tr_{article_id}"
            ):

                with st.spinner("Translating..."):

                    translated_title = translate_text(
                        title,
                        lang_code
                    )

                    translated_summary = translate_text(
                        summary,
                        lang_code
                    )

                    st.success("Translation")

                    st.markdown("### 📝 Title")

                    st.write(translated_title)

                    st.markdown("### 📄 Summary")

                    st.write(translated_summary)

        # ----------------------------------------
        # Listen (TTS)
        # ----------------------------------------

        with btn2:

            audio_url = (
                f"http://127.0.0.1:8000/audio/"
                f"{article_id}?lang={lang_code}"
            )

            st.audio(audio_url)

        # ----------------------------------------
        # Read Article
        # ----------------------------------------

        with btn3:

            st.link_button(
                "🔗 Read Full Article",
                link,
                use_container_width=True
            )

    st.divider()

# ----------------------------------------------------
# Pagination Controls
# ----------------------------------------------------

st.divider()

left, center, right = st.columns([1, 2, 1])

with left:

    if st.session_state.page > 1:

        if st.button(
            "⬅ Previous",
            use_container_width=True
        ):

            st.session_state.page -= 1
            st.rerun()

with center:

    st.markdown(
        f"""
        <div style="
            text-align:center;
            font-size:18px;
            font-weight:bold;
            padding-top:8px;
        ">
            Page {st.session_state.page} of {total_pages}
        </div>
        """,
        unsafe_allow_html=True
    )

with right:

    if st.session_state.page < total_pages:

        if st.button(
            "Next ➡",
            use_container_width=True
        ):

            st.session_state.page += 1
            st.rerun()

st.divider()

# ----------------------------------------------------
# Footer
# ----------------------------------------------------

st.caption(
    f"""
Showing **{len(page_articles)}** articles on this page.

Total matching articles: **{len(filtered)}**

Total articles in database: **{len(articles)}**
"""
)

st.success("✅ Regional News loaded successfully.")