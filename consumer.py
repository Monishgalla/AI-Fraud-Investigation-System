from kafka import KafkaConsumer
import json
import joblib
import pandas as pd
import psycopg2

# Load trained XGBoost model
model = joblib.load("xgboost_fraud_model.pkl")

# PostgreSQL connection
conn = psycopg2.connect(
    host="localhost",
    database="fraud_db",
    user="postgres",
    password="password"
)

cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS raw_transactions_v2 (

    transaction_id TEXT PRIMARY KEY,

    customer_id TEXT,

    cc_num TEXT,

    amt NUMERIC,

    category TEXT,

    merchant TEXT,

    lat FLOAT,

    long FLOAT,

    merch_lat FLOAT,

    merch_long FLOAT,

    gender TEXT,

    city TEXT,

    state TEXT,

    city_pop BIGINT,

    job TEXT,

    hour INTEGER,

    day_of_week INTEGER,

    month INTEGER,

    distance FLOAT,

    merch_zipcode FLOAT,

    fraud_history_count INTEGER,

    customer_risk_profile TEXT,

    card_status TEXT,

    timestamp TIMESTAMP
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS processed_transactions_v2 (

    transaction_id TEXT PRIMARY KEY,

    merchant_encoded INTEGER,

    category_encoded INTEGER,

    amt NUMERIC,

    gender_encoded INTEGER,

    city_encoded INTEGER,

    state_encoded INTEGER,

    lat FLOAT,

    long FLOAT,

    city_pop BIGINT,

    job_encoded INTEGER,

    merch_lat FLOAT,

    merch_long FLOAT,

    merch_zipcode INTEGER,

    hour INTEGER,

    day_of_week INTEGER,

    month INTEGER,

    distance FLOAT,

    fraud_score FLOAT,

    risk_level TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS transactions_v2 (

    transaction_id TEXT PRIMARY KEY,

    customer_id TEXT,

    amount NUMERIC,

    merchant TEXT,

    category TEXT,

    location TEXT,

    fraud_score FLOAT,

    risk_level TEXT,

    fraud_history_count INTEGER,

    customer_risk_profile TEXT,

    card_status TEXT,

    is_fraud INTEGER,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()
# Features used for ML prediction
FEATURE_COLS = [
    'merchant',
    'category',
    'amt',
    'gender',
    'city',
    'state',
    'lat',
    'long',
    'city_pop',
    'job',
    'merch_lat',
    'merch_long',
    'merch_zipcode',
    'hour',
    'day_of_week',
    'month',
    'distance'
]

# Encode categorical features
def encode(val):
    if isinstance(val, str):
        return abs(hash(val)) % 10000
    return val if val is not None else 0

# Kafka Consumer
consumer = KafkaConsumer(
    'transactions',
    bootstrap_servers='localhost:9092',
    value_deserializer=lambda x: json.loads(x.decode('utf-8')),
    auto_offset_reset='latest',
    group_id='fraud-scoring-group'
)

print("Consumer started... detecting fraud transactions")

# Continuously consume transactions
for message in consumer:

    tx = message.value

    print(tx.keys())

    # ==========================================
    # STORE RAW KAFKA DATA
    # ==========================================

    cur.execute("""
        INSERT INTO raw_transactions_v2 (
            transaction_id,
            customer_id,
            cc_num,
            amt,
            category,
            merchant,
            lat,
            long,
            merch_lat,
            merch_long,
            gender,
            city,
            state,
            city_pop,
            job,
            hour,
            day_of_week,
            month,
            distance,
            merch_zipcode,
            fraud_history_count,
            customer_risk_profile,
            card_status,
            timestamp
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (transaction_id) DO NOTHING
    """, (
        tx.get("transaction_id"),
        tx.get("customer_id"),
        tx.get("cc_num"),
        tx.get("amt"),
        tx.get("category"),
        tx.get("merchant"),
        tx.get("lat"),
        tx.get("long"),
        tx.get("merch_lat"),
        tx.get("merch_long"),
        tx.get("gender"),
        tx.get("city"),
        tx.get("state"),
        tx.get("city_pop"),
        tx.get("job"),
        tx.get("hour"),
        tx.get("day_of_week"),
        tx.get("month"),
        tx.get("distance"),
        tx.get("merch_zipcode"),
        tx.get("fraud_history_count"),
        tx.get("customer_risk_profile"),
        tx.get("card_status"),  
        tx.get("timestamp")
    ))

    # ==========================================
    # PREPROCESS DATA
    # ==========================================

    features = {
        col: encode(tx.get(col, 0))
        for col in FEATURE_COLS
    }

    df = pd.DataFrame([features])

    # ==========================================
    # ML FRAUD PREDICTION
    # ==========================================

    score = model.predict_proba(df)[:, 1][0]

    predicted_fraud = int(score >= 0.5)

    risk = (
        "HIGH" if score >= 0.5
        else "MEDIUM" if score >= 0.2
        else "LOW"
    )

    print(
        f"""
    =================================
    Customer ID: {tx.get('customer_id')}
    Amount: ${tx.get('amt')}
    Merchant: {tx.get('merchant')}
    Fraud Score: {score:.4f}
    Risk Level: {risk}
    Fraud: {predicted_fraud}
    =================================
    """
    )
    # ==========================================
    # STORE PREPROCESSED DATA
    # ==========================================

    cur.execute("""
        INSERT INTO processed_transactions_v2 (
            transaction_id,
            merchant_encoded,
            category_encoded,
            amt,
            gender_encoded,
            city_encoded,
            state_encoded,
            lat,
            long,
            city_pop,
            job_encoded,
            merch_lat,
            merch_long,
            merch_zipcode,
            hour,
            day_of_week,
            month,
            distance,
            fraud_score,
            risk_level
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (transaction_id) DO NOTHING
    """, (

        tx.get("transaction_id"),

        features["merchant"],
        features["category"],

        features["amt"],

        features["gender"],

        features["city"],

        features["state"],

        features["lat"],
        features["long"],

        features["city_pop"],

        features["job"],

        features["merch_lat"],
        features["merch_long"],

        features["merch_zipcode"],

        features["hour"],
        features["day_of_week"],
        features["month"],

        features["distance"],

        float(score),

        risk
    ))

    # ==========================================
    # STORE FINAL FRAUD RESULT
    # ==========================================

    cur.execute("""
        INSERT INTO transactions_v2 (
            transaction_id,
            customer_id,
            amount,
            merchant,
            category,
            location,
            fraud_score,
            risk_level,
            fraud_history_count,
            customer_risk_profile,  
            card_status,
            is_fraud
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (transaction_id) DO NOTHING
    """, (
        tx.get("transaction_id"),
        tx.get("customer_id"),
        tx.get("amt"),
        tx.get("merchant"),
        tx.get("category"),
        tx.get("state"),
        float(score),
        risk,
        tx.get("fraud_history_count"),
        tx.get("customer_risk_profile"),
        tx.get("card_status"),
        predicted_fraud
    ))

    # Commit all inserts
    conn.commit()

    print("Inserted RAW + PREPROCESSED + FINAL data into PostgreSQL")