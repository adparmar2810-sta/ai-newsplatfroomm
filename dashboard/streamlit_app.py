import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dashboard.utils.geo import get_user_region, get_region_display_name

st.set_page_config(
    page_title="AI News Platform",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded"
)

with st.sidebar:
    st.title("📰 AI News Platform")
    st.caption("Self-hosted AI News Intelligence")
    st.divider()
    
    st.page_link("streamlit_app.py", label="🏠 Dashboard")
    st.page_link("pages/1_📰_Articles.py", label="📰 Latest News")
    st.page_link("pages/2_🔍_Search.py", label="🔍 Search")
    st.page_link("pages/3_🤖_Ask_AI.py", label="🤖 AI Chat")
    st.page_link("pages/4_🕸️_Knowledge_Graph.py", label="🕸️ Knowledge Graph")
    st.page_link("pages/5_📈_Trending_News.py", label="📈 Trending News")
    st.page_link("pages/6_📊_Regional_News.py", label="📊 Regional News")
    
    st.divider()
    
    if "user_region" not in st.session_state:
        st.session_state.user_region = get_user_region()
    st.caption(f"📍 Detected: {get_region_display_name(st.session_state.user_region)}")
    
    # ✅ NEW: Language selector
    st.divider()
    lang = st.selectbox("🌐 Language", ["English", "Hindi", "Gujarati"], index=0)
    st.session_state.language = lang
    
    st.caption("v0.2.0 | Built with ❤️")

st.title("📊 Dashboard")
st.markdown("Welcome to the AI News Intelligence Platform.")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("📰 Articles", "Loading...")
with col2:
    st.metric("🔍 Search", "Ready")
with col3:
    st.metric("🧠 AI", "Online")

st.info("Use the sidebar to navigate to different features.")