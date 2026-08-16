import streamlit as st
import pandas as pd
from datetime import datetime
from dashboard.utils.api_client import search, debug_search

st.set_page_config(page_title="Search", page_icon="🔍", layout="wide")
st.title("🔍 Smart News Search")
st.caption("Search articles by keyword with AI-powered relevance ranking")

for key, default in [
    ("search_query", ""),
    ("search_results", []),
    ("last_search", ""),
    ("selected_region", "All Regions"),
]:
    if key not in st.session_state:
        st.session_state[key] = default

col1, col2, col3 = st.columns([3, 1, 1])

with col1:
    search_query = st.text_input(
        "🔎 Enter search keyword",
        value=st.session_state.search_query,
        placeholder="e.g. Gujarat Budget, AI Technology, Climate Change...",
        key="search_input"
    )

INDIAN_STATES = [
    "All Regions", "Andhra Pradesh", "Delhi", "Gujarat", "Haryana", "Karnataka",
    "Kerala", "Maharashtra", "Tamil Nadu", "Telangana", "Uttar Pradesh", "West Bengal"
]

with col2:
    selected_region = st.selectbox(
        "🌍 Region Filter",
        INDIAN_STATES,
        index=INDIAN_STATES.index(st.session_state.selected_region) if st.session_state.selected_region in INDIAN_STATES else 0
    )
    st.session_state.selected_region = selected_region

with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    search_clicked = st.button("🚀 Search", use_container_width=True, type="primary")

# -------------------------------------------------------------
# 🐞 DEBUG SECTION – will show after each search
# -------------------------------------------------------------
debug_placeholder = st.empty()

if search_clicked or (search_query and search_query != st.session_state.last_search):
    if not search_query.strip():
        st.warning("⚠️ Please enter a search keyword.")
    else:
        st.session_state.search_query = search_query
        st.session_state.last_search = search_query

        with st.spinner("🔍 Searching for '" + search_query + "'..."):
            try:
                # ---- DEBUG 1: call the API and capture raw response ----
                debug_info = debug_search(search_query)
                with debug_placeholder.expander("🐞 Debug Info (API response)", expanded=True):
                    st.write("**Request URL:**", f"{debug_info.get('url', 'N/A')}")
                    st.write("**Status Code:**", debug_info.get('status_code', 'N/A'))
                    st.write("**Raw Text (first 500 chars):**", debug_info.get('text', '')[:500])
                    if debug_info.get('json'):
                        st.write("**Parsed JSON keys:**", list(debug_info['json'].keys()))
                        st.write("**Number of results:**", len(debug_info['json'].get('results', [])))
                    else:
                        st.warning("⚠️ Could not parse JSON – check backend response")

                # ---- DEBUG 2: call the actual search function ----
                results_list = search(search_query, selected_region if selected_region != "All Regions" else None)
                st.session_state.search_results = results_list or []

                # ---- DEBUG 3: show the results list ----
                st.write("**Results returned by `search()`:**", type(results_list), len(results_list))
                if results_list:
                    st.write("First result sample:", results_list[0] if results_list else "None")

            except Exception as e:
                st.error("❌ Search failed: " + str(e))
                st.session_state.search_results = []

# -------------------------------------------------------------
# Normal display (unchanged from your code)
# -------------------------------------------------------------
results = st.session_state.search_results

if results:
    df = pd.DataFrame(results)
    df = df.loc[:, ~df.columns.duplicated()]

    if selected_region != "All Regions" and 'region' in df.columns:
        df = df[df['region'].str.contains(selected_region, case=False, na=False)]

    if df.empty:
        st.warning("😕 No articles found for '" + st.session_state.search_query + "' in **" + selected_region + "**.")
        st.info("💡 Try: A broader keyword, 'All Regions' filter, or check if articles are ingested")
    else:
        cols = st.columns(4)
        cols[0].metric("Total Results", len(df))
        if "sentiment" in df.columns:
            pos = len(df[df["sentiment"] == "Positive"])
            neg = len(df[df["sentiment"] == "Negative"])
            cols[1].metric("😊 Positive", pos, delta=str(round(pos/len(df)*100)) + "%")
            cols[2].metric("😟 Negative", neg, delta=str(round(neg/len(df)*100)) + "%")
            cols[3].metric("⚪ Neutral", len(df) - pos - neg)

        st.divider()
        st.success("✅ Found **" + str(len(df)) + "** articles for '" + st.session_state.search_query + "'")

        if "score" in df.columns:
            df = df.sort_values("score", ascending=False)
        elif "published" in df.columns:
            df["published"] = pd.to_datetime(df["published"], errors="coerce")
            df = df.sort_values("published", ascending=False)

        for idx, (_, row) in enumerate(df.iterrows()):
            title = row.get("title", "Untitled")
            link = row.get("link", "#")
            summary = row.get("summary", "")
            source = row.get("source", "Unknown")
            region = row.get("region", "World")
            published = row.get("published", "")
            sentiment = row.get("sentiment", "Neutral")
            sentiment_score = row.get("sentiment_score", 0.0)
            score = row.get("score", None)

            try:
                if published:
                    dt = pd.to_datetime(published)
                    date_str = dt.strftime("%b %d, %Y %I:%M %p")
                else:
                    date_str = "Date unknown"
            except:
                date_str = "Date unknown"

            display_summary = (summary[:280] + "...") if len(summary) > 280 else (summary or "No summary available.")

            sentiment_colors = {
                "Positive": ("#4CAF50", "#4CAF5020", "😊"),
                "Negative": ("#F44336", "#F4433620", "😟"),
                "Neutral": ("#FFC107", "#FFC10720", "😐"),
            }
            border_color, bg_color, emoji = sentiment_colors.get(sentiment, ("#888", "#88888820", "😐"))

            relevance_badge = ""
            if score:
                relevance_badge = '<span style="background: #2196F3; color: white; padding: 2px 8px; border-radius: 10px; font-size: 11px;">Relevance: ' + str(round(score, 2)) + '</span>'

            score_text = "(" + str(round(sentiment_score, 2)) + ")" if sentiment_score else ""

            card_html = '<div style="background: ' + bg_color + '; border-radius: 12px; padding: 16px 20px; margin-bottom: 12px; border-left: 4px solid ' + border_color + '; color: #e0e0e0;">'
            card_html += '<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">'
            card_html += '<div style="display: flex; gap: 8px; align-items: center;">'
            card_html += '<span style="background: #2d2d2d; color: #aaa; padding: 2px 10px; border-radius: 12px; font-size: 11px;">#' + str(idx + 1) + '</span>'
            card_html += relevance_badge
            card_html += '</div>'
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
            card_html += '<span>🔗 <a href="' + link + '" target="_blank" style="color: #4CAF50;">Read Full Article</a></span>'
            card_html += '</div></div>'

            st.markdown(card_html, unsafe_allow_html=True)

        with st.expander("📋 View All Results as Table"):
            display_df = df.copy()
            if "published" in display_df.columns:
                display_df["published"] = pd.to_datetime(display_df["published"], errors="coerce")
            st.dataframe(display_df, use_container_width=True, use_container_height=True)

            csv = display_df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download CSV", csv, "search_results_" + search_query.replace(" ", "_") + ".csv", "text/csv")

elif not search_query and not results:
    st.info("👆 Enter a keyword above and click **Search** to find articles.")

    st.subheader("🔥 Popular Searches")
    popular = ["Gujarat", "Budget 2026", "AI Technology", "Climate Change", "Elections", "Cricket"]
    cols = st.columns(len(popular))
    for i, term in enumerate(popular):
        if cols[i].button(term, key="pop_" + term, use_container_width=True):
            st.session_state.search_query = term
            st.rerun()

else:
    st.info("👆 Enter a keyword and click **Search**.")