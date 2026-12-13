import streamlit as st

from dashboard.utils.api_client import ask

st.set_page_config(page_title="Ask AI", page_icon="🤖", layout="wide")

st.title("🤖 Ask AI – Smart News Assistant")
st.caption("Ask questions about news articles. The AI searches the database and gives accurate answers with sources.")

if "messages" not in st.session_state:
    st.session_state.messages = []

# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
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


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def render_sources(sources):
    if not sources:
        return
    st.markdown("**📚 Sources:**")
    for s in sources[:3]:
        if not isinstance(s, dict):
            continue
        title = str(s.get("title", "Untitled")).replace("[", "(").replace("]", ")")
        src = s.get("source", "Unknown")
        link = str(s.get("link", "") or "")
        if link.startswith(("http://", "https://")):
            st.markdown("• [" + title + "](" + link + ") (" + str(src) + ")")
        else:
            st.markdown("• " + title + " (" + str(src) + ")")


def parse_answer(data):
    """Backend ka response dict ho ya plain string – dono chalega."""
    if isinstance(data, str):
        return data, []
    if isinstance(data, dict):
        answer = data.get("answer") or data.get("response") or data.get("result")
        sources = data.get("sources") or []
        if not answer:
            answer = "I could not find a relevant answer. Try rephrasing your question."
        return str(answer), sources
    return "I could not find a relevant answer. Try rephrasing your question.", []


# ------------------------------------------------------------------
# Chat history
# ------------------------------------------------------------------
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("error"):
            st.error(msg["content"])
        else:
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                render_sources(msg.get("sources"))

# ------------------------------------------------------------------
# New question
# ------------------------------------------------------------------
if prompt := st.chat_input("Ask me anything about the news..."):
    # History = last 4 valid messages BEFORE this prompt
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[-4:]
        if not m.get("error")
    ]

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Thinking..."):
                data = ask(prompt, history=history if history else None)
            answer, sources = parse_answer(data)

            st.markdown(answer)
            render_sources(sources)

            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": sources}
            )
        except Exception as e:
            error_msg = "❌ Sorry, I encountered an error: " + str(e)
            st.error(error_msg)
            st.session_state.messages.append(
                {"role": "assistant", "content": error_msg, "error": True}
            )