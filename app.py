"""Streamlit app for chatting with a PDF using RAG."""

from __future__ import annotations

import os
from typing import Optional

import streamlit as st
from dotenv import load_dotenv

from backend import RAGChatbot


def get_chatbot() -> RAGChatbot:
    if "chatbot" not in st.session_state:
        st.session_state.chatbot = RAGChatbot()
    return st.session_state.chatbot


def ensure_api_key() -> Optional[str]:
    saved_key = os.getenv("OPENAI_API_KEY")
    if saved_key:
        return saved_key

    st.warning("Set the `OPENAI_API_KEY` environment variable before using the app.")
    return None


def main() -> None:
    load_dotenv()
    st.set_page_config(page_title="PDF Chatbot", page_icon="📄")
    st.title("PDF Chatbot with RAG")
    st.caption("Upload a PDF and ask questions about its content.")

    if ensure_api_key() is None:
        st.stop()

    chatbot = get_chatbot()

    with st.sidebar:
        st.header("PDF Upload")
        uploaded_file = st.file_uploader("Upload a PDF file", type="pdf")
        if uploaded_file:
            try:
                chatbot.index_pdf(uploaded_file.read(), uploaded_file.name)
                st.success(f"Indexed `{uploaded_file.name}` successfully!")
                st.session_state["uploaded_name"] = uploaded_file.name
            except Exception as exc:  # noqa: BLE001
                st.error(f"Failed to index PDF: {exc}")

        if st.button("Reset conversation"):
            chatbot.reset()
            st.success("Conversation reset.")

    uploaded_name = st.session_state.get("uploaded_name")
    if uploaded_name:
        st.info(f"Active document: `{uploaded_name}`")
    else:
        st.info("Upload a PDF to start chatting.")

    if chatbot.has_index:
        for message in chatbot.history:
            with st.chat_message(message["role"]):
                st.write(message["content"])

        user_prompt = st.chat_input("Ask about the PDF...")
        if user_prompt:
            with st.chat_message("user"):
                st.write(user_prompt)
            try:
                answer = chatbot.chat(user_prompt)
                with st.chat_message("assistant"):
                    st.write(answer)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Error generating answer: {exc}")
    else:
        st.stop()


if __name__ == "__main__":
    main()


