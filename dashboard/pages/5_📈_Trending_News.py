import streamlit as st
import requests
import pandas as pd
import re
import html as html_lib
from datetime import datetime
from dashboard.utils.api_client import get_articles

st.set_page_config(page_title="Trending News", page_icon="📈", layout="wide")
st.title("📈 Trending News")
st.caption("Auto-updating trending articles ranked by recency and impact")

# Helper to clean raw HTML from text/summaries
def clean_text(text):
    if text is None: return ""
    text = re.sub(r"<[^>]+>", " ", str(text)) # Remove HTML tags
    text = html_lib.unescape(text)
    return re.sub(r"\s+", " ", text).strip()

for key, default in [
    ("trending_articles", []),
    ("last_refresh", None),
    ("auto_refresh", True),
    ("refresh_interval", 30),
]:
    if key not in st.session_state:
        st.session_state[key] = default

if st.session_state.auto_refresh and st.session_state.last_refresh:
    elapsed = (datetime.now() - st.session_state.last_refresh).total_seconds()
    if elapsed > st.session_state.refresh_interval * 60:
        st.session_state.trending_articles = []
        st.rerun()

with st.sidebar:
    st.header("⚙️ Settings")

    st.session_state.auto_refresh = st.toggle("🔄 Auto Refresh", value=st.session_state.auto_refresh)
    if st.session_state.auto_refresh:
        st.session_state.refresh_interval = st.slider("Refresh every (minutes)", 5, 120, 30, 5)

    st.divider()

    if st.button("🔄 Refresh Now", use_container_width=True, type="primary"):
        st.session_state.trending_articles = []
        st.session_state.last_refresh = datetime.now()
        st.rerun()

    st.divider()

    if st.button("📥 Fetch Latest News", use_container_width=True):
        with st.spinner("Fetching news from feeds..."):
            try:
                resp = requests.post("http://127.0.0.1:8000/ingest", timeout=60)
                if resp.status_code == 200:
                    data = resp.json()
                    added = data.get('added', 0)
                    st.success("✅ Added " + str(added) + " new articles!")
                    st.session_state.trending_articles = []
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error("❌ Error: " + str(resp.status_code))
            except Exception as e:
                st.error("❌ Connection error: " + str(e))

    st.divider()
    last_refresh_text = st.session_state.last_refresh.strftime('%H:%M:%S') if st.session_state.last_refresh else 'Never'
    st.caption("Last refresh: " + last_refresh_text)

if not st.session_state.trending_articles:
    with st.spinner("Loading trending articles..."):
        articles = get_articles()
        st.session_state.trending_articles = articles or []
        st.session_state.last_refresh = datetime.now()

articles = st.session_state.trending_articles

if not articles:
    st.warning("📭 No articles found. Click **Fetch Latest News** to ingest articles.")
    st.stop()

def calculate_trending_score(article):
    score = 0
    sentiment_score = abs(article.get("sentiment_score", 0) or 0)
    score += sentiment_score * 40

    try:
        pub = article.get("published", "")
        if pub:
            dt = datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
            hours_ago = (datetime.now(dt.tzinfo) - dt).total_seconds() / 3600
            recency_score = max(0, 35 - hours_ago * 0.5)
            score += recency_score
    except:
        score += 10

    source = str(article.get("source", "")).lower()
    premium_sources = ["bbc", "reuters", "the hindu", "ndtv", "times of india"]
    if any(s in source for s in premium_sources):
        score += 15
    else:
        score += 5

    summary = str(article.get("summary", ""))
    if len(summary) > 500:
        score += 10
    elif len(summary) > 200:
        score += 5

    return round(score, 2)

for article in articles:
    article["trending_score"] = calculate_trending_score(article)

trending = sorted(articles, key=lambda x: x.get("trending_score", 0), reverse=True)

# Top Banner
if trending:
    top = trending[0]
    top_summary = clean_text(top.get('summary', ''))
    top_summary_display = (top_summary[:200] + '...') if len(top_summary) > 200 else top_summary or 'No summary'
    
    banner_html = f'''
    <div style="background: linear-gradient(135deg, #1e3a5f 0%, #2d5a3d 100%); border-radius: 16px; padding: 24px; margin-bottom: 20px; color: white;">
        <div style="font-size: 12px; color: #4CAF50; font-weight: 600; margin-bottom: 8px;">🔥 TOP TRENDING</div>
        <h2 style="margin: 0 0 12px 0; font-size: 22px;">
            <a href="{top.get('link', '#')}" target="_blank" style="color: white; text-decoration: none;">{clean_text(top.get('title', 'No Title'))}</a>
        </h2>
        <p style="margin: 0; color: #ccc; font-size: 14px; line-height: 1.5;">{top_summary_display}</p>
        <div style="display: flex; gap: 16px; margin-top: 12px; font-size: 12px; color: #aaa;">
            <span>📰 {clean_text(top.get('source', 'Unknown'))}</span>
            <span>🌍 {clean_text(top.get('region', 'World'))}</span>
            <span>⭐ Score: {top.get('trending_score', 0)}</span>
        </div>
    </div>
    '''
    st.markdown(banner_html, unsafe_allow_html=True)

st.divider()
st.subheader("📊 Top Trending Articles")

# Displaying the list (No tabs, No buttons)
for idx, article in enumerate(trending[:20]):
    with st.container(border=True):
        cols = st.columns([5, 1])
        
        with cols[0]:
            # Clean title and make it a clickable link
            title = clean_text(article.get('title', 'No Title'))
            link = article.get('link', '#')
            st.markdown(f"**#{idx + 1}** [{title}]({link})")
            
            source = clean_text(article.get('source', 'Unknown'))
            region = clean_text(article.get('region', 'World'))
            st.caption(f"📎 {source} | 🌍 {region}")
            
            summary = clean_text(article.get("summary", ""))
            st.write((summary[:200] + "...") if len(summary) > 200 else summary or "No summary")
            
        with cols[1]:
            # Only show the trending score, no sentiment
            st.metric("Trend Score", article.get("trending_score", 0))

# Analytics Section
st.divider()
st.subheader("📈 Trending Analytics")

if articles:
    df = pd.DataFrame(articles)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Articles by Region**")
        if "region" in df.columns:
            region_counts = df["region"].fillna("World").value_counts().head(10)
            st.bar_chart(region_counts)

    with col2:
        st.markdown("**Top Sources**")
        if "source" in df.columns:
            source_counts = df["source"].fillna("Unknown").value_counts().head(10)
            st.bar_chart(source_counts)