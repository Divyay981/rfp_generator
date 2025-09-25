# pages/2_💬_Chat_Assistant.py

import streamlit as st
from backend.openai_client import chat_with_rfp_assistant
from backend.vector_store import save_to_vector_db

st.set_page_config(page_title="💬 RFP Chat Assistant", layout="wide")
st.title("💬 Step 2: Chat with RFP Assistant")

# Session states
for key, default in {
    "chat_history": [],
    "rfp_ready": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state.chat_history:
    st.session_state.chat_history = [
        {"role": "system", "content": (
            "You are an expert RFP assistant. Collect:\n"
            "1. Executive Summary\n"
            "2. Objectives\n"
            "3. Scope of Work\n"
            "4. Deliverables/Timeline\n"
            "5. Technical Requirements\n"
            "6. Architecture & Integration\n"
            "7. Vendor Qualifications\n"
            "8. Evaluation Criteria\n"
            "9. Submission Guidelines\n"
            "Ask one thing at a time, give examples. DO NOT generate the RFP now. "
            "When done, say: 'All information captured. Proceed to Step 3.'"
        )},
        {"role": "assistant", "content": "👋 Hi! Let’s start. What is your project about?"}
    ]

for msg in st.session_state.chat_history:
    if msg["role"] != "system":
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

if prompt := st.chat_input("Your answer..."):
    st.chat_message("user").markdown(prompt)
    st.session_state.chat_history.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            reply = chat_with_rfp_assistant(st.session_state.chat_history)
            st.markdown(reply)
            st.session_state.chat_history.append({"role": "assistant", "content": reply})

            if "all information captured. proceed to step 3" in reply.lower():
                st.success("✅ Chat complete!")

                all_chat = "\n".join(
                    f"{m['role']}: {m['content']}" for m in st.session_state.chat_history
                )
                save_to_vector_db("rfp-chat", all_chat, metadata={"source": "chat"})
                st.success("💾 Saved! Please go to **Step 3**.")
