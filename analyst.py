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
    page_title="Fraud Dashboard",
    page_icon="🚨",
    layout="wide"
)

st.title("🚨 Real-Time Fraud Detection Dashboard")

# -----------------------------
# LOAD FRAUD DATA
# -----------------------------

query = """
SELECT *
FROM transactions_V2
WHERE is_fraud = 1
ORDER BY created_at DESC
"""

df = pd.read_sql(query, engine)

# -----------------------------
# KPIs
# -----------------------------

col1, col2 = st.columns(2)

col1.metric(
    "Fraud Transactions",
    len(df)
)

col2.metric(
    "Fraud Amount",
    f"${df['amount'].sum():,.2f}"
)

st.divider()

# -----------------------------
# TRANSACTIONS
# -----------------------------

st.subheader("📋 Fraud Transactions")
h1, h2, h3, h4, h5, h6, h7 = st.columns(
    [4, 4, 2, 3, 2, 2, 2]
)

h1.markdown("**Transaction ID**")
h2.markdown("**Customer ID**")
h3.markdown("**Amount**")
h4.markdown("**Merchant**")
h5.markdown("**Location**")
h6.markdown("**Status**")
h7.markdown("**Action**")

for _, row in df.iterrows():

    c1, c2, c3, c4, c5, c6, c7 = st.columns(
        [4, 4, 2, 3, 2, 2, 2]
    )

    c1.write(
        str(row["transaction_id"])[:15] + "..."
    )

    c2.write(
        str(row["customer_id"])[:15] + "..."
    )

    c3.write(
        f"${row['amount']:.2f}"
    )

    c4.write(
        row["merchant"]
    )

    c5.write(
        row["location"]
    )

    c6.write(
        "🚨 Fraud"
    )

    if c7.button(
        "Investigate",
        key=str(row["transaction_id"])
    ):

        st.session_state["selected_row"] = {
            "transaction_id": str(row["transaction_id"]),
            "customer_id": str(row["customer_id"]),
            "amount": float(row["amount"]),
            "merchant": row["merchant"],
            "location": row["location"],
            "is_fraud": int(row["is_fraud"])
        }

        st.rerun()

st.divider()

# ---------------------------------
# FRAUD ANALYST COPILOT
# ---------------------------------

if "selected_row" in st.session_state:

    txn = st.session_state["selected_row"]

    st.header("🤖 Fraud Analyst Copilot")

    with st.expander(
        "Selected Transaction",
        expanded=True
    ):

        st.write(
            f"**Transaction ID:** {txn['transaction_id']}"
        )

        st.write(
            f"**Customer ID:** {txn['customer_id']}"
        )

        st.write(
            f"**Amount:** ${txn['amount']}"
        )

        st.write(
            f"**Merchant:** {txn['merchant']}"
        )

        st.write(
            f"**Location:** {txn['location']}"
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:

        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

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

        with st.chat_message("user"):
            st.markdown(prompt)

        system_prompt = f"""
You are a Fraud Investigation Assistant.

Transaction:

ID: {txn['transaction_id']}
Customer ID: {txn['customer_id']}
Amount: {txn['amount']}
Merchant: {txn['merchant']}
Location: {txn['location']}

Provide:
1. Risk Assessment
2. Fraud Indicators
3. Recommended Action

Keep answers concise.
"""

        with st.chat_message("assistant"):

            with st.spinner("Analyzing..."):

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

                answer = response[
                    "message"
                ]["content"]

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