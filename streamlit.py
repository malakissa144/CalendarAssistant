import streamlit as st
from agent import chat

st.set_page_config(
    page_title="Calendar Assistant",
    page_icon="📅"
)

st.title("📅 Calendar Assistant")
st.write("Your personal AI assistant for managing your calendar.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

user_input = st.chat_input("How can I help you?")

if user_input:
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Working on your request..."):
            try:
                response = chat(user_input)
                st.write(response)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response
                })

            except Exception as e:
                st.error(f"An error occurred: {e}")
