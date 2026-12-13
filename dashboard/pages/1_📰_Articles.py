import html as html_lib
import re
from datetime import date

import pandas as pd
import streamlit as st

from dashboard.utils.api_client import get_articles

IST = "Asia/Kolkata"

st.set_page_config(page_title="Articles", page_icon="📰", layout="wide")
st.title("📰 Latest News Articles")
st.caption("Browse and filter news articles from all sources")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def parse_dates(series):
    """RSS dates mixed formats mein aati hain (ISO, RFC822, +0530...)."""
    try:
        return pd.to_datetime(series, errors="coerce", utc=True, format="mixed")
    except (TypeError, ValueError):
        return pd.to_datetime(series, errors="coerce", utc=True)


def clean(text, limit=None):
    if text is None:
        return ""
    text = re.sub(r"<[^>]+>", " ", str(text))
    text = html_lib.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if limit and len(text) > limit:
        text = text[:limit].rstrip() + "..."
    return html_lib.escape(text)


def safe_link(link):
    link = str(link or "").strip()
    return html_lib.escape(link, quote=True) if link.startswith(("http://", "https://")) else "#"


# ------------------------------------------------------------------
# Load + normalise data
# ------------------------------------------------------------------
with st.spinner("Loading articles..."):
    articles = get_articles(limit=500)

if not articles:
    st.info("📭 No articles found. Please ingest news first.")
    st.stop()

df = pd.DataFrame(articles)
df = df.loc[:, ~df.columns.duplicated()].copy()

for col, default in [
    ("title", "Untitled"), ("link", "#"), ("summary", ""), ("source", "Unknown"),
    ("region", "World"), ("sentiment", "Neutral"), ("category", "General"),
]:
    if col not in df.columns:
        df[col] = default
    df[col] = df[col].fillna(default).replace("", default) if col != "summary" else df[col].fillna("")

if "sentiment_score" not in df.columns:
    df["sentiment_score"] = 0.0
df["sentiment_score"] = pd.to_numeric(df["sentiment_score"], errors="coerce").fillna(0.0)
df["sentiment"] = df["sentiment"].astype(str).str.title()

if "published" not in df.columns:
    df["published"] = None
df["published"] = parse_dates(df["published"]).dt.tz_convert(IST)

valid_dates = df["published"].dropna()
min_d = valid_dates.min().date() if len(valid_dates) else date.today()
max_d = valid_dates.max().date() if len(valid_dates) else date.today()

# ------------------------------------------------------------------
# Sidebar filters (live – Apply button ki zaroorat nahi)
# ------------------------------------------------------------------
RANGES = ["All Time", "Last 7 Days", "Last 30 Days", "Last 90 Days", "Custom"]
DAYS = {"Last 7 Days": 7, "Last 30 Days": 30, "Last 90 Days": 90}

regions = ["All Regions"] + sorted(df["region"].astype(str).unique().tolist())
categories = ["All Categories"] + sorted(df["category"].astype(str).unique().tolist())
sentiments = ["All Sentiments"] + sorted(df["sentiment"].unique().tolist())

# state valid rakho (data change hone par purani value option se gayab ho sakti hai)
for key, options in [("f_region", regions), ("f_category", categories), ("f_sentiment", sentiments)]:
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]


def reset_filters():
    st.session_state.f_range = "All Time"
    st.session_state.f_region = "All Regions"
    st.session_state.f_category = "All Categories"
    st.session_state.f_sentiment = "All Sentiments"
    st.session_state.f_search = ""


with st.sidebar:
    st.header("🔍 Filters")

    st.subheader("📅 Date Range")
    selected_range = st.selectbox("Time range", RANGES, key="f_range")

    start_ts, end_ts = None, None
    if selected_range == "Custom":
        c1, c2 = st.columns(2)
        start_d = c1.date_input("Start", value=min_d, key="f_start")
        end_d = c2.date_input("End", value=max_d, key="f_end")
        if isinstance(start_d, date) and isinstance(end_d, date):
            start_ts = pd.Timestamp(start_d).tz_localize(IST)
            end_ts = pd.Timestamp(end_d).tz_localize(IST) + pd.Timedelta(days=1)
    elif selected_range in DAYS:
        start_ts = pd.Timestamp.now(tz=IST) - pd.Timedelta(days=DAYS[selected_range])

    selected_region = st.selectbox("🌍 Region", regions, key="f_region")
    selected_category = st.selectbox("📂 Category", categories, key="f_category")
    search_term = st.text_input("🔎 Search in title", key="f_search")
    selected_sentiment = st.selectbox("😊 Sentiment", sentiments, key="f_sentiment")

    st.button("🔄 Reset filters", use_container_width=True, on_click=reset_filters)

# ------------------------------------------------------------------
# Apply filters
# ------------------------------------------------------------------
filtered_df = df
if start_ts is not None:
    filtered_df = filtered_df[filtered_df["published"] >= start_ts]
if end_ts is not None:
    filtered_df = filtered_df[filtered_df["published"] < end_ts]
if selected_region != "All Regions":
    filtered_df = filtered_df[filtered_df["region"] == selected_region]
if selected_category != "All Categories":
    filtered_df = filtered_df[filtered_df["category"] == selected_category]
if search_term:
    filtered_df = filtered_df[
        filtered_df["title"].astype(str).str.contains(search_term, case=False, na=False, regex=False)
    ]
if selected_sentiment != "All Sentiments":
    filtered_df = filtered_df[filtered_df["sentiment"] == selected_sentiment]

with st.sidebar:
    st.divider()
    st.caption("📊 **" + str(len(filtered_df)) + "** articles match")
    st.caption("📦 Total loaded: **" + str(len(df)) + "**")

# ------------------------------------------------------------------
# Main area
# ------------------------------------------------------------------
if filtered_df.empty:
    st.warning("😕 No articles match your filters. Try adjusting them.")
    if selected_range != "All Time" and len(df):
        st.info(
            "💡 Date range '" + selected_range + "' set hai. Database mein sabse naya article "
            + str(max_d) + " ka hai – 'All Time' try karo."
        )
    if (df["region"] == "World").all():
        st.info("💡 Saare articles ka region 'World' hai – backfill_region.py run karo.")
    st.stop()

filtered_df = filtered_df.sort_values("published", ascending=False, na_position="last")

cols = st.columns(4)
cols[0].metric("Articles", len(filtered_df))
pos = int((filtered_df["sentiment"] == "Positive").sum())
neg = int((filtered_df["sentiment"] == "Negative").sum())
cols[1].metric("😊 Positive", pos)
cols[2].metric("😟 Negative", neg)
cols[3].metric("⚪ Neutral", len(filtered_df) - pos - neg)

st.divider()

show_n = st.selectbox("Cards to show", [25, 50, 100, 500], index=0)

sentiment_colors = {
    "Positive": ("#4CAF50", "#4CAF5020", "😊"),
    "Negative": ("#F44336", "#F4433620", "😟"),
    "Neutral": ("#FFC107", "#FFC10720", "😐"),
}

for _, row in filtered_df.head(show_n).iterrows():
    title = clean(row["title"]) or "Untitled"
    link = safe_link(row["link"])
    summary = clean(row["summary"], limit=300) or "No summary available."
    source = clean(row["source"])
    region = clean(row["region"])
    category = clean(row["category"])
    sentiment = row["sentiment"]
    sentiment_score = float(row["sentiment_score"])

    pub = row["published"]
    date_str = pub.strftime("%b %d, %Y %I:%M %p") if pd.notna(pub) else "Date unknown"

    border_color, bg_color, emoji = sentiment_colors.get(sentiment, ("#888888", "#88888820", "😐"))
    score_text = "(" + str(round(sentiment_score, 2)) + ")" if sentiment_score else ""

    # Koi newline/blank line nahi – warna Markdown card tod deta hai
    card_html = (
        '<div style="background:' + bg_color + ';border-radius:12px;padding:16px 20px;margin-bottom:12px;'
        'border-left:4px solid ' + border_color + ';color:#e0e0e0;">'
        '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
        '<span style="background:#2d2d2d;color:#aaa;padding:2px 10px;border-radius:12px;font-size:11px;">'
        + category + "</span>"
        '<span style="color:' + border_color + ';font-size:13px;font-weight:600;">'
        + emoji + " " + html_lib.escape(sentiment) + " " + score_text + "</span></div>"
        '<h3 style="margin:0 0 6px 0;font-size:17px;font-weight:600;">'
        '<a href="' + link + '" target="_blank" style="color:#ffffff;text-decoration:none;">' + title + "</a></h3>"
        '<p style="margin:4px 0 0 0;font-size:14px;color:#b0b0b0;line-height:1.5;">' + summary + "</p>"
        '<div style="display:flex;flex-wrap:wrap;gap:14px;margin-top:10px;font-size:12px;color:#888;">'
        "<span>📅 " + date_str + "</span><span>📰 " + source + "</span><span>🌍 " + region + "</span>"
        "</div></div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)

if len(filtered_df) > show_n:
    st.caption("Showing first " + str(show_n) + " of " + str(len(filtered_df)) + " – 'Cards to show' badhao.")

with st.expander("📋 View as Table"):
    display_cols = [c for c in ["title", "source", "region", "category", "published", "sentiment"]
                    if c in filtered_df.columns]
    st.dataframe(filtered_df[display_cols], use_container_width=True)