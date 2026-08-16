import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from dashboard.utils.api_client import get_articles

st.set_page_config(page_title="Articles", page_icon="📰", layout="wide")
st.title("📰 Latest News Articles")
st.caption("Browse and filter news articles from all sources")

with st.spinner("Loading articles..."):
    articles = get_articles(limit=500)

if not articles:
    st.info("📭 No articles found. Please ingest news first.")
    st.stop()

df = pd.DataFrame(articles)
if "published" in df.columns:
    df["published"] = pd.to_datetime(df["published"], errors="coerce")
    df = df.dropna(subset=["published"])
    df["published_date"] = df["published"].dt.date

for key, default in [
    ("filters_applied", False),
    ("date_range", "Last 30 Days"),
    ("start_date", (datetime.now() - timedelta(days=30)).date()),
    ("end_date", datetime.now().date()),
    ("region", "All Regions"),
    ("search_term", ""),
    ("category", "All Categories"),
]:
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("🔍 Filters")
    st.subheader("📅 Date Range")
    date_options = ["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days", "Custom"]
    selected_range = st.selectbox("Time range", date_options,
                                   index=date_options.index(st.session_state.date_range))
    st.session_state.date_range = selected_range

    now = datetime.now().date()
    if selected_range == "Custom":
        col1, col2 = st.columns(2)
        with col1:
            st.session_state.start_date = st.date_input("Start", value=st.session_state.start_date)
        with col2:
            st.session_state.end_date = st.date_input("End", value=st.session_state.end_date)
    else:
        days_map = {"Last 7 Days": 7, "Last 30 Days": 30, "Last 90 Days": 90}
        st.session_state.start_date = now - timedelta(days=days_map.get(selected_range, 0)) if selected_range in days_map else None
        st.session_state.end_date = now

    regions = ["All Regions"] + sorted(df["region"].dropna().unique().tolist())
    st.session_state.region = st.selectbox("🌍 Region", regions,
                                            index=regions.index(st.session_state.region) if st.session_state.region in regions else 0)

    categories = ["All Categories"] + sorted(df["category"].dropna().unique().tolist()) if "category" in df.columns else ["All Categories"]
    st.session_state.category = st.selectbox("📂 Category", categories,
                                              index=categories.index(st.session_state.category) if st.session_state.category in categories else 0)

    st.session_state.search_term = st.text_input("🔎 Search in title", value=st.session_state.search_term)

    if "sentiment" in df.columns:
        sentiments = ["All Sentiments"] + sorted(df["sentiment"].dropna().unique().tolist())
        selected_sentiment = st.selectbox("😊 Sentiment", sentiments, index=0)
    else:
        selected_sentiment = "All Sentiments"

    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Apply", use_container_width=True):
            st.session_state.filters_applied = True
            st.rerun()
    with col2:
        if st.button("🔄 Reset", use_container_width=True):
            for key, val in [("filters_applied", False), ("date_range", "Last 30 Days"),
                             ("start_date", (datetime.now() - timedelta(days=30)).date()),
                             ("end_date", datetime.now().date()), ("region", "All Regions"),
                             ("search_term", ""), ("category", "All Categories")]:
                st.session_state[key] = val
            st.rerun()

    temp_df = df.copy()
    if st.session_state.start_date is not None:
        temp_df = temp_df[(temp_df["published_date"] >= st.session_state.start_date) &
                          (temp_df["published_date"] <= st.session_state.end_date)]
    if st.session_state.region != "All Regions":
        temp_df = temp_df[temp_df["region"] == st.session_state.region]
    if st.session_state.search_term:
        temp_df = temp_df[temp_df["title"].str.contains(st.session_state.search_term, case=False, na=False)]
    if st.session_state.category != "All Categories" and "category" in temp_df.columns:
        temp_df = temp_df[temp_df["category"] == st.session_state.category]
    if selected_sentiment != "All Sentiments" and "sentiment" in temp_df.columns:
        temp_df = temp_df[temp_df["sentiment"] == selected_sentiment]

    st.divider()
    st.caption("📊 **" + str(len(temp_df)) + "** articles match")
    st.caption("📦 Total in DB: **" + str(len(df)) + "**")

if st.session_state.filters_applied:
    filtered_df = df.copy()

    if st.session_state.start_date is not None:
        filtered_df = filtered_df[(filtered_df["published_date"] >= st.session_state.start_date) &
                                  (filtered_df["published_date"] <= st.session_state.end_date)]
    if st.session_state.region != "All Regions":
        filtered_df = filtered_df[filtered_df["region"] == st.session_state.region]
    if st.session_state.search_term:
        filtered_df = filtered_df[filtered_df["title"].str.contains(st.session_state.search_term, case=False, na=False)]
    if st.session_state.category != "All Categories" and "category" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["category"] == st.session_state.category]
    if selected_sentiment != "All Sentiments" and "sentiment" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["sentiment"] == selected_sentiment]

    if filtered_df.empty:
        st.warning("😕 No articles match your filters. Try adjusting them.")
    else:
        filtered_df = filtered_df.sort_values("published", ascending=False)

        cols = st.columns(4)
        cols[0].metric("Articles", len(filtered_df))
        if "sentiment" in filtered_df.columns:
            pos = len(filtered_df[filtered_df["sentiment"] == "Positive"])
            neg = len(filtered_df[filtered_df["sentiment"] == "Negative"])
            cols[1].metric("😊 Positive", pos)
            cols[2].metric("😟 Negative", neg)
            cols[3].metric("⚪ Neutral", len(filtered_df) - pos - neg)

        st.divider()

        for _, row in filtered_df.iterrows():
            title = row.get("title", "Untitled")
            link = row.get("link", "#")
            summary = row.get("summary", "")
            source = row.get("source", "Unknown")
            region = row.get("region", "World")
            published = row.get("published")
            sentiment = row.get("sentiment", "Neutral")
            sentiment_score = row.get("sentiment_score", 0.0)
            category = row.get("category", "General")

            date_str = published.strftime("%b %d, %Y %I:%M %p") if published else "Date unknown"
            display_summary = (summary[:300] + "...") if len(summary) > 300 else (summary or "No summary available.")

            sentiment_colors = {
                "Positive": ("#4CAF50", "#4CAF5020"),
                "Negative": ("#F44336", "#F4433620"),
                "Neutral": ("#FFC107", "#FFC10720"),
            }
            border_color, bg_color = sentiment_colors.get(sentiment, ("#888", "#88888820"))
            emoji = {"Positive": "😊", "Negative": "😟", "Neutral": "😐"}.get(sentiment, "😐")
            score_text = "(" + str(round(sentiment_score, 2)) + ")" if sentiment_score else ""

            card_html = '<div style="background: ' + bg_color + '; border-radius: 12px; padding: 16px 20px; margin-bottom: 12px; border-left: 4px solid ' + border_color + '; color: #e0e0e0;">'
            card_html += '<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">'
            card_html += '<span style="background: #2d2d2d; color: #aaa; padding: 2px 10px; border-radius: 12px; font-size: 11px;">' + category + '</span>'
            card_html += '<span style="color: ' + border_color + '; font-size: 13px; font-weight: 600;">' + emoji + " " + sentiment + " " + score_text + '</span>'
            card_html += '</div>'
            card_html += '<h3 style="margin: 0 0 6px 0; color: #ffffff; font-size: 17px; font-weight: 600;">'
            card_html += '<a href="' + link + '" target="_blank" style="color: #ffffff; text-decoration: none;">' + title + '</a>'
            card_html += '</h3>'
            card_html += '<p style="margin: 4px 0 0 0; font-size: 14px; color: #b0b0b0; line-height: 1.5;">' + display_summary + '</p>'
            card_html += '<div style="display: flex; flex-wrap: wrap; gap: 14px; margin-top: 10px; font-size: 12px; color: #888;">'
            card_html += '<span>📅 ' + date_str + '</span>'
            card_html += '<span>📰 ' + source + '</span>'
            card_html += '<span>🌍 ' + region + '</span>'
            card_html += '</div></div>'

            st.markdown(card_html, unsafe_allow_html=True)

        with st.expander("📋 View as Table"):
            display_cols = ["title", "source", "region", "published", "sentiment"]
            if "category" in filtered_df.columns:
                display_cols.insert(3, "category")
            st.dataframe(filtered_df[display_cols], use_container_width=True)
else:
    st.info("👈 Set your filters in the sidebar and click **Apply Filters** to see results.")

    st.subheader("📌 Latest 5 Articles Preview")
    preview_df = df.sort_values("published", ascending=False).head(5)
    for _, row in preview_df.iterrows():
        with st.container():
            cols = st.columns([6, 1])
            title_text = row.get("title", "Untitled")
            source_text = row.get("source", "Unknown")
            region_text = row.get("region", "World")
            pub_text = str(row.get("published", "N/A"))
            preview_text = "**" + title_text + "**  \n📰 " + source_text + " | 🌍 " + region_text + " | 📅 " + pub_text
            cols[0].markdown(preview_text)
            sentiment = row.get("sentiment", "Neutral")
            emoji = {"Positive": "😊", "Negative": "😟", "Neutral": "😐"}.get(sentiment, "😐")
            cols[1].caption(emoji + " " + sentiment)
            st.divider()