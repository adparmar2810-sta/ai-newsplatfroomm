import streamlit as st
from dashboard.utils.api_client import ask

st.set_page_config(page_title="Ask AI", page_icon="🤖", layout="wide")

st.markdown("""
<style>
.chat-container { max-width: 900px; margin: 0 auto; }
.user-msg { background: #1e3a5f; border-radius: 16px 16px 4px 16px; padding: 12px 16px; margin: 8px 0 8px auto; max-width: 80%; color: #e0e0e0; }
.ai-msg { background: #2d2d2d; border-radius: 16px 16px 16px 4px; padding: 12px 16px; margin: 8px auto 8px 0; max-width: 80%; color: #e0e0e0; border-left: 3px solid #4CAF50; }
.typing-dot { display: inline-block; width: 6px; height: 6px; background: #4CAF50; border-radius: 50%; animation: typing 1.4s infinite; margin: 0 2px; }
.typing-dot:nth-child(2) { animation-delay: 0.2s; }
.typing-dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes typing { 0%, 60%, 100% { transform: translateY(0); } 30% { transform: translateY(-8px); } }
</style>
""", unsafe_allow_html=True)

st.title("🤖 Ask AI – Smart News Assistant")
st.caption("Ask questions about news articles. The AI searches the database and gives accurate answers with sources.")

for key, default in [
    ("messages", []),
]:
    if key not in st.session_state:
        st.session_state[key] = default

with st.sidebar:
    st.header("💬 Chat Controls")

    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("📊 Chat Stats")
    st.caption("Messages: **" + str(len(st.session_state.messages)) + "**")

    st.divider()
    st.subheader("💡 Tips")
    st.caption("• Ask about specific topics")
    st.caption("• Ask for summaries")
    st.caption("• Request comparisons")

    st.divider()
    if st.button("🔄 New Conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.markdown('<div class="chat-container">', unsafe_allow_html=True)

for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.markdown('<div class="user-msg">' + msg["content"] + '</div>', unsafe_allow_html=True)
    else:
        sources_html = ""
        if msg.get("sources"):
            sources_html = '<div style="margin-top: 10px; padding-top: 8px; border-top: 1px solid #444;">'
            sources_html += '<span style="font-size: 11px; color: #888;">📚 Sources:</span>'
            for s in msg["sources"][:3]:
                title = s.get('title', 'Untitled')
                source = s.get('source', 'Unknown')
                link = s.get('link', '#')
                sources_html += '<div style="font-size: 12px; color: #4CAF50; margin-top: 2px;">• <a href="' + link + '" target="_blank" style="color: #4CAF50;">' + title + '</a> (' + source + ')</div>'
            sources_html += '</div>'

        st.markdown('<div class="ai-msg">' + msg["content"] + sources_html + '</div>', unsafe_allow_html=True)

st.markdown('</div>', unsafe_allow_html=True)

if prompt := st.chat_input("Ask me anything about the news..."):
    st.session_state.messages.append({"role": "user", "content": prompt})

    st.markdown('<div class="user-msg">' + prompt + '</div>', unsafe_allow_html=True)

    typing_placeholder = st.empty()
    typing_html = """
    <div class="ai-msg" style="display: flex; align-items: center; gap: 4px;">
        <span class="typing-dot"></span><span class="typing-dot"></span><span class="typing-dot"></span>
        <span style="color: #888; font-size: 13px; margin-left: 8px;">Thinking...</span>
    </div>
    """
    typing_placeholder.markdown(typing_html, unsafe_allow_html=True)

    try:
        # Build history from last 4 messages for context
        history = []
        for msg in st.session_state.messages[-5:-1]:
            history.append({"role": msg["role"], "content": msg["content"]})

        data = ask(prompt, history=history if history else None)
        answer = data.get("answer", "I could not find a relevant answer. Try rephrasing your question.")
        sources = data.get("sources", [])

        typing_placeholder.empty()

        sources_html = ""
        if sources:
            sources_html = '<div style="margin-top: 10px; padding-top: 8px; border-top: 1px solid #444;">'
            sources_html += '<span style="font-size: 11px; color: #888;">📚 Sources:</span>'
            for s in sources[:3]:
                title = s.get('title', 'Untitled')
                src = s.get('source', 'Unknown')
                link = s.get('link', '#')
                sources_html += '<div style="font-size: 12px; color: #4CAF50; margin-top: 2px;">• <a href="' + link + '" target="_blank" style="color: #4CAF50;">' + title + '</a> (' + src + ')</div>'
            sources_html += '</div>'

        st.markdown('<div class="ai-msg">' + answer + sources_html + '</div>', unsafe_allow_html=True)

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer,
            "sources": sources,
        })

    except Exception as e:
        typing_placeholder.empty()
        error_msg = "❌ Sorry, I encountered an error: " + str(e)
        st.markdown('<div class="ai-msg" style="border-left-color: #F44336;">' + error_msg + '</div>', unsafe_allow_html=True)
        st.session_state.messages.append({"role": "assistant", "content": error_msg})