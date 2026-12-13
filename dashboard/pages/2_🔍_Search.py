import streamlit as st
import pandas as pd
import html as html_lib
import re
from dashboard.utils.api_client import search

st.set_page_config(page_title="Search", page_icon="🔍", layout="wide")
st.title("🔍 Smart News Search")
st.caption("Search by keyword. If nothing is found, AI will find related articles and summarize them.")

for key, default in [("search_query", ""), ("search_results", []), ("ai_summary", ""), ("is_semantic", False), ("last_search", None)]:
    if key not in st.session_state: st.session_state[key] = default

def clean_html(text):
    if text is None: return ""
    text = re.sub(r"<[^>]+>", " ", str(text))
    return html_lib.unescape(re.sub(r"\s+", " ", text).strip())

# Search Form (Region dropdown removed, full width search bar)
with st.form("search_form"):
    query = st.text_input("Search", placeholder="e.g. What happened in Gujarat today?, AI, Elections...", label_visibility="collapsed")
    submitted = st.form_submit_button("🔍 Search", use_container_width=True, type="primary")

if submitted and query:
    with st.spinner("Searching database and generating AI answer..."):
        try:
            # We no longer pass the region argument
            raw = search(query)
            
            st.session_state.search_results = raw.get("results", [])
            st.session_state.ai_summary = raw.get("ai_summary", "")
            st.session_state.is_semantic = raw.get("is_semantic", False)
            st.session_state.search_query = query
            st.session_state.last_search = query
        except Exception as e:
            st.error(f"Search failed: {e}")

# Display AI Summary
if st.session_state.ai_summary:
    st.info(f"🤖 **AI Summary:** {st.session_state.ai_summary}")

# Display Results
if st.session_state.search_results:
    st.success(f"Found **{len(st.session_state.search_results)}** matches for **'{st.session_state.search_query}'**.")
    
    if st.session_state.is_semantic:
        st.caption("*(No exact keyword matches found. Showing AI-related articles instead.)*")
    
    st.divider()
    
    for item in st.session_state.search_results:
        title = clean_html(item.get("title", "Untitled"))
        link = item.get("link", "#")
        summary = clean_html(item.get("summary", "No summary available."))
        source = clean_html(item.get("source", "Unknown"))
        reg = clean_html(item.get("region", "World"))
        
        try:
            dt = pd.to_datetime(item.get("published", ""), errors="coerce")
            date_str = dt.strftime("%b %d, %Y") if pd.notna(dt) else "Unknown date"
        except: 
            date_str = "Unknown date"

        with st.container(border=True):
            st.markdown(f"### [{title}]({link})")
            st.caption(f"📰 **{source}** | 📅 {date_str} | 🌍 {reg}")
            st.write(summary)
            st.link_button("Read Full Article", link, type="secondary")

elif st.session_state.last_search:
    st.warning(f"😕 No articles found for **'{st.session_state.last_search}'** in the database.")
    st.info("💡 Go to the **Articles** page and click **Fetch Latest News** to populate the database.")
else:
    st.info("👆 Enter a keyword above and click **Search**.")