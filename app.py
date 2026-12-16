"""Web version of the Japan Travel Planner (Streamlit chat interface).

Run:  streamlit run app.py
Needs the environment variable GEMINI_API_KEY (see README).
"""

import streamlit as st

import planner

WELCOME = (
    "Hi! I'm your Japan travel planner. Tell me about your trip: "
    "how many days, which area, and what you love (temples, food, nature...)."
)

st.set_page_config(page_title="Japan Travel Planner", page_icon="🗾")


@st.cache_resource
def get_resources():
    """Open the database and the LLM client once, not on every click."""
    return planner.connect()


collection, llm = get_resources()

if "conversation" not in st.session_state:
    st.session_state.conversation = planner.Conversation()
    st.session_state.messages = [{"role": "assistant", "content": WELCOME, "sources": []}]

conversation = st.session_state.conversation
prefs = conversation.prefs

# Sidebar: the trip profile the assistant has understood so far
with st.sidebar:
    st.header("Your trip")
    if prefs.cities:
        cities = ", ".join(prefs.cities)
    elif prefs.open_to_suggestions:
        cities = "assistant's choice"
    else:
        cities = "–"
    st.markdown(f"**Days:** {prefs.days or '–'}")
    st.markdown(f"**Cities:** {cities}")
    st.markdown(f"**Interests:** {', '.join(prefs.interests) or '–'}")
    if st.button("Start over"):
        del st.session_state["conversation"]
        del st.session_state["messages"]
        st.rerun()
    st.divider()
    st.caption(
        "Answers are grounded in Wikivoyage travel guides stored in a ChromaDB "
        "vector database (RAG) and written by a Gemini LLM."
    )

st.title("🗾 Japan Travel Planner")


def show(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message["sources"]:
            with st.expander("Sources"):
                st.write(", ".join(message["sources"]))


for message in st.session_state.messages:
    show(message)

if text := st.chat_input("e.g. 5 days in Kansai, I love temples and street food"):
    st.session_state.messages.append({"role": "user", "content": text, "sources": []})
    show(st.session_state.messages[-1])
    with st.spinner("Planning your trip..."):
        reply = planner.respond(collection, llm, conversation, text)
    st.session_state.messages.append(
        {"role": "assistant", "content": reply.text, "sources": reply.sources}
    )
    st.rerun()  # redraw so the sidebar shows the updated trip profile
