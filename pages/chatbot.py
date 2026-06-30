import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from ollama import chat
import time

# -----------------------------
# DATABASE
# -----------------------------

engine = create_engine(
    "postgresql://postgres:password@localhost:5432/fraud_db"
)

# -----------------------------
# PAGE CONFIG
# -----------------------------

st.set_page_config(
    page_title="Fraud Analyst Copilot",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 Fraud Analyst Copilot")

# -----------------------------
# CHECK TRANSACTION
# -----------------------------

if "selected_transaction" not in st.session_state:

    st.error(
        "No transaction selected."
    )

    st.stop()

transaction_id = (
    st.session_state[
        "selected_transaction"
    ]
)

# -----------------------------
# LOAD TRANSACTION
# -----------------------------

query = f"""
SELECT *
FROM transactions
WHERE transaction_id = '{transaction_id}'
"""

df = pd.read_sql(
    query,
    engine
)

if df.empty:

    st.error(
        "Transaction not found."
    )

    st.stop()

txn = df.iloc[0]

# -----------------------------
# TRANSACTION CARD
# -----------------------------

with st.container():

    st.subheader(
        "🚨 Selected Transaction"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.info(
            f"""
Transaction ID

{txn['transaction_id']}
"""
        )

        st.info(
            f"""
Amount

${txn['amount']}
"""
        )

    with col2:

        st.info(
            f"""
Merchant

{txn['merchant']}
"""
        )

        st.info(
            f"""
Location

{txn['location']}
"""
        )

st.divider()

# -----------------------------
# CHAT HISTORY
# -----------------------------

if "messages" not in st.session_state:

    st.session_state.messages = []

for msg in st.session_state.messages:

    with st.chat_message(
        msg["role"]
    ):
        st.markdown(
            msg["content"]
        )

# -----------------------------
# USER QUESTION
# -----------------------------

prompt = st.chat_input(
    "Ask about this transaction..."
)

if prompt:

    st.session_state.messages.append(
        {
            "role": "user",
            "content": prompt
        }
    )

    with st.chat_message(
        "user"
    ):
        st.markdown(prompt)

    system_prompt = f"""
You are an expert Fraud Investigation Assistant.

Transaction Details:

Transaction ID:
{txn['transaction_id']}

Amount:
{txn['amount']}

Merchant:
{txn['merchant']}

Location:
{txn['location']}

Provide:

1. Risk Assessment
2. Fraud Indicators
3. Recommended Action

Keep response under 100 words.
"""

    with st.chat_message(
        "assistant"
    ):

        with st.spinner(
            "Analyzing..."
        ):

            start = time.time()

            response = chat(
                model="llama3:latest",
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                options={
                    "temperature": 0.1,
                    "num_predict": 120
                }
            )

            answer = (
                response["message"]["content"]
            )

            elapsed = round(
                time.time() - start,
                2
            )

            st.markdown(answer)

            st.caption(
                f"⚡ Generated in {elapsed} sec"
            )

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer
        }
    )

# -----------------------------
# BACK BUTTON
# -----------------------------

st.divider()

if st.button(
    "⬅ Back to Dashboard"
):

    st.switch_page(
        "analyst.py"
    )