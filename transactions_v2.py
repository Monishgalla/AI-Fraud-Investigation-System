import pandas as pd
import hashlib
from sqlalchemy import create_engine, text

# ----------------------------------
# POSTGRES CONNECTION
# ----------------------------------

engine = create_engine(
    "postgresql://postgres:password@localhost:5432/fraud_db"
)

# ----------------------------------
# CUSTOMER TOKEN GENERATOR
# ----------------------------------

def create_customer_token(cc_num):
    return (
        "CUST_" +
        hashlib.sha256(
            str(cc_num).encode()
        ).hexdigest()[:12].upper()
    )

# ----------------------------------
# LOAD RAW DATA
# ----------------------------------

query = """
SELECT
    transaction_id,
    cc_num,
    merchant,
    amt,
    state,
    created_at
FROM raw_transactions
"""

df = pd.read_sql(query, engine)

print(f"Loaded {len(df)} rows")

# ----------------------------------
# CREATE TOKEN
# ----------------------------------

df["customer_token"] = df["cc_num"].apply(
    create_customer_token
)

# ----------------------------------
# TRANSFORM DATA
# ----------------------------------

transactions_v2 = pd.DataFrame()

transactions_v2["transaction_id"] = df["transaction_id"]

transactions_v2["customer_token"] = df["customer_token"]

transactions_v2["amount"] = df["amt"]

transactions_v2["merchant"] = df["merchant"]

transactions_v2["location"] = df["state"]

transactions_v2["created_at"] = pd.to_datetime(
    df["created_at"]
)

# Temporary values
# Replace later using your ML predictions

transactions_v2["is_fraud"] = 0

# ----------------------------------
# DROP TABLE IF EXISTS
# ----------------------------------

with engine.begin() as conn:

    conn.execute(
        text(
            """
            DROP TABLE IF EXISTS transactions_v2
            """
        )
    )

print("Old transactions_v2 removed")

# ----------------------------------
# WRITE TABLE
# ----------------------------------

transactions_v2.to_sql(
    "transactions_v2",
    engine,
    if_exists="replace",
    index=False
)

print("transactions_v2 created")

# ----------------------------------
# VERIFY
# ----------------------------------

verify = pd.read_sql(
    """
    SELECT
        customer_token,
        COUNT(*) AS total_transactions
    FROM transactions_v2
    GROUP BY customer_token
    ORDER BY total_transactions DESC
    LIMIT 10
    """,
    engine
)

print("\nTop Customers:")
print(verify)