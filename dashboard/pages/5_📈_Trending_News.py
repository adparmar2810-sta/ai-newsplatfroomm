import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from dashboard.utils.api_client import get_articles

st.set_page_config(page_title="Trending News", page_icon="📈", layout="wide")
st.title("📈 Trending News")
st.caption("Auto-updating trending articles ranked by sentiment impact and recency")

for key, default in [
    ("trending_articles", []),
    ("last_refresh", None),
    ("auto_refresh", True),
    ("refresh_interval", 30),
    ("selected_article", None),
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
    sentiment_score = abs(article.get("sentiment_score", 0))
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

    source = article.get("source", "").lower()
    premium_sources = ["bbc", "reuters", "the hindu", "ndtv", "times of india"]
    if any(s in source for s in premium_sources):
        score += 15
    else:
        score += 5

    summary = article.get("summary", "")
    if len(summary) > 500:
        score += 10
    elif len(summary) > 200:
        score += 5

    return round(score, 2)

for article in articles:
    article["trending_score"] = calculate_trending_score(article)

trending = sorted(articles, key=lambda x: x.get("trending_score", 0), reverse=True)

if trending:
    top = trending[0]
    top_summary = top.get('summary', '')
    top_summary_display = (top_summary[:200] + '...') if len(top_summary) > 200 else top_summary or 'No summary'

    banner_html = '<div style="background: linear-gradient(135deg, #1e3a5f 0%, #2d5a3d 100%); border-radius: 16px; padding: 24px; margin-bottom: 20px; color: white;">'
    banner_html += '<div style="font-size: 12px; color: #4CAF50; font-weight: 600; margin-bottom: 8px;">🔥 TOP TRENDING</div>'
    banner_html += '<h2 style="margin: 0 0 12px 0; font-size: 22px;">'
    banner_html += '<a href="' + top.get('link', '#') + '" target="_blank" style="color: white; text-decoration: none;">' + top.get('title', 'No Title') + '</a>'
    banner_html += '</h2>'
    banner_html += '<p style="margin: 0; color: #ccc; font-size: 14px; line-height: 1.5;">' + top_summary_display + '</p>'
    banner_html += '<div style="display: flex; gap: 16px; margin-top: 12px; font-size: 12px; color: #aaa;">'
    banner_html += '<span>📰 ' + top.get('source', 'Unknown') + '</span>'
    banner_html += '<span>🌍 ' + top.get('region', 'World') + '</span>'
    banner_html += '<span>⭐ Score: ' + str(top.get('trending_score', 0)) + '</span>'
    banner_html += '</div></div>'

    st.markdown(banner_html, unsafe_allow_html=True)

st.divider()

st.subheader("📊 Trending Articles")

tab1, tab2, tab3 = st.tabs(["🔥 All Trending", "😊 Positive", "😟 Negative"])

def display_trending(article_list, filter_type):
    if not article_list:
        st.info("No " + filter_type.lower() + " trending articles found.")
        return

    for idx, article in enumerate(article_list):
        with st.container(border=True):
            cols = st.columns([5, 1, 1, 1])

            with cols[0]:
                st.markdown("**#" + str(idx + 1) + "** " + article.get('title', 'No Title'))
                st.caption("📎 " + article.get('source', 'Unknown') + " | 🌍 " + article.get('region', 'World'))
                summary = article.get("summary", "")
                st.write((summary[:180] + "...") if len(summary) > 180 else summary or "No summary")

            with cols[1]:
                sentiment = article.get("sentiment", "Neutral")
                score = article.get("sentiment_score", 0)
                if sentiment == "Positive":
                    st.success("😊 " + sentiment + "\n" + str(round(score, 2)))
                elif sentiment == "Negative":
                    st.error("😟 " + sentiment + "\n" + str(round(score, 2)))
                else:
                    st.info("⚪ " + sentiment + "\n" + str(round(score, 2)))

            with cols[2]:
                st.metric("Score", article.get("trending_score", 0))

            with cols[3]:
                if st.button("🎬 Preview", key="preview_" + str(article.get('id', idx))):
                    st.info("🎬 Video preview coming soon...")

                if st.button("✅ Approve", key="approve_" + str(article.get('id', idx))):
                    with st.spinner("Generating video..."):
                        try:
                            resp = requests.post("http://127.0.0.1:8000/generate-video/" + str(article.get('id', idx)), timeout=60)
                            if resp.status_code == 200:
                                result = resp.json()
                                youtube_url = result.get('upload_results', {}).get('youtube', 'N/A')
                                st.success("✅ Uploaded! [YouTube](" + youtube_url + ")")
                            else:
                                st.error("❌ Failed: " + str(resp.status_code))
                        except Exception as e:
                            st.error("❌ Error: " + str(e))

with tab1:
    display_trending(trending[:20], "All")

with tab2:
    positive = [a for a in trending if a.get("sentiment") == "Positive"]
    display_trending(positive[:20], "Positive")

with tab3:
    negative = [a for a in trending if a.get("sentiment") == "Negative"]
    display_trending(negative[:20], "Negative")

st.divider()
st.subheader("📈 Trending Analytics")

if articles:
    df = pd.DataFrame(articles)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Sentiment Distribution**")
        if "sentiment" in df.columns:
            sentiment_counts = df["sentiment"].value_counts()
            st.bar_chart(sentiment_counts)

    with col2:
        st.markdown("**Articles by Region**")
        if "region" in df.columns:
            region_counts = df["region"].value_counts().head(10)
            st.bar_chart(region_counts)

    st.markdown("**Top Sources**")
    if "source" in df.columns:
        source_counts = df["source"].value_counts().head(10)
        st.bar_chart(source_counts)