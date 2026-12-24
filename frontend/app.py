"""The Streamlit chat page of the Library Assistant (from Tutorial 12)."""

import os

import requests
import streamlit as st

# Read the API address from an environment variable.
# Default: the API running on this computer (no Docker).
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/ask")

st.title("Sunrise Library Assistant")
st.write("Ask me about discussion rooms or library late fees.")

if "messages" not in st.session_state:  # create the chat history once
    st.session_state.messages = []

for msg in st.session_state.messages:  # redraw the history on every rerun
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("Ask about rooms or late fees")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        try:
            with st.spinner("The agent is thinking..."):
                response = requests.post(API_URL, json={"text": question})
            result = response.json()
            answer = result["answer"]
            st.write(answer)
        except requests.exceptions.ConnectionError:
            answer = "Cannot reach the API. Is the backend running?"
            st.error(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
