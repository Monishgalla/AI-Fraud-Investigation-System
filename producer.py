from kafka import KafkaProducer
from faker import Faker
import json
import random
import time
from datetime import datetime

fake = Faker()

# ==========================================
# KAFKA PRODUCER
# ==========================================

producer = KafkaProducer(
    bootstrap_servers='localhost:9092',
    value_serializer=lambda x: json.dumps(x).encode('utf-8')
)

# ==========================================
# TRANSACTION CATEGORIES
# ==========================================

CATEGORIES = [
    "grocery_pos",
    "misc_net",
    "entertainment",
    "gas_transport",
    "shopping_net",
    "food_dining"
]

# ==========================================
# HIGH-RISK MERCHANTS
# ==========================================

HIGH_RISK_MERCHANTS = [
    "CryptoX",
    "DarkPayments",
    "QuickCash",
    "OffshorePay"
]

# ==========================================
# CREATE PERSISTENT CUSTOMERS
# ==========================================

CUSTOMERS = []

for _ in range(100):

    home_lat = round(random.uniform(25, 48), 4)
    home_long = round(random.uniform(-120, -70), 4)

    customer = {

        "customer_id": fake.uuid4(),

        "cc_num": str(random.randint(1000000000, 9999999999)),

        "gender": random.choice(["M", "F"]),

        "city": fake.city(),

        "state": fake.state_abbr(),

        "job": fake.job(),

        "home_lat": home_lat,

        "home_long": home_long,

        "city_pop": random.randint(1000, 500000),

        "normal_categories": random.sample(CATEGORIES, 2),

        "normal_amount_min": 10,

        "normal_amount_max": 300,

        "transaction_count": 0,

        "fraud_count": 0,

        "risk_profile": random.choice([
            "LOW",
            "LOW",
            "LOW",
            "MEDIUM",
            "HIGH"
        ]),

        "card_status": "ACTIVE"
    }

    CUSTOMERS.append(customer)

# ==========================================
# GENERATE TRANSACTION
# ==========================================

def generate_transaction():

    # Select only ACTIVE cards
    active_customers = [
        c for c in CUSTOMERS
        if c["card_status"] == "ACTIVE"
    ]

    customer = random.choice(active_customers)

    customer["transaction_count"] += 1

    # ==========================================
    # DETERMINE FRAUD PROBABILITY
    # ==========================================

    global count

# Force 10 frauds every 1000 transactions
    is_suspicious = (count % 100 == 0)


    # ==========================================
    # NORMAL TRANSACTION
    # ==========================================

    if not is_suspicious:

        amt = round(random.uniform(
            customer["normal_amount_min"],
            customer["normal_amount_max"]
        ), 2)

        hour = random.randint(8, 22)

        distance = round(random.uniform(1, 15), 2)

        merchant = fake.company()

        category = random.choice(
            customer["normal_categories"]
        )

        lat = customer["home_lat"]

        long = customer["home_long"]

        state = customer["state"]

        city = customer["city"]

    # ==========================================
    # FRAUD TRANSACTION
    # ==========================================

    else:

        customer["fraud_count"] += 1

        amt = round(random.uniform(5000, 15000), 2)

        hour = random.choice([1, 2, 3, 4])

        distance = round(random.uniform(50, 300), 2)

        merchant = random.choice(HIGH_RISK_MERCHANTS)

        category = random.choice(CATEGORIES)

        # Simulate geographic anomaly
        lat = round(random.uniform(25, 48), 4)

        long = round(random.uniform(-120, -70), 4)

        state = fake.state_abbr()

        city = fake.city()

        # Occasionally block card after repeated fraud
        if customer["fraud_count"] >= 3:
            customer["card_status"] = "BLOCKED"

    # ==========================================
    # BUILD TRANSACTION
    # ==========================================

    transaction = {

        "transaction_id": fake.uuid4(),

        "customer_id": customer["customer_id"],

        "cc_num": customer["cc_num"],

        "amt": amt,

        "category": category,

        "merchant": merchant,

        "lat": lat,

        "long": long,

        "merch_lat": round(
            lat + random.uniform(-2, 2),
            4
        ),

        "merch_long": round(
            long + random.uniform(-2, 2),
            4
        ),

        "gender": customer["gender"],

        "city": city,

        "state": state,

        "city_pop": customer["city_pop"],

        "job": customer["job"],

        "hour": hour,

        "day_of_week": random.randint(0, 6),

        "month": random.randint(1, 12),

        "distance": distance,

        "merch_zipcode": float(
            random.randint(10000, 99999)
        ),

        "timestamp": datetime.now().isoformat(),

        "customer_risk_profile":
            customer["risk_profile"],

        "fraud_history_count":
            customer["fraud_count"],

        "card_status":
            customer["card_status"]
    }

    return transaction

# ==========================================
# START STREAMING
# ==========================================

print("Starting intelligent fraud producer...")

count = 0

while True:

    count += 1

    transaction = generate_transaction()

    producer.send(
        'transactions',
        value=transaction
    )

    print(
        f"[{count}] "
        f"Card: {transaction['cc_num']} | "
        f"Amount: ${transaction['amt']} | "
        f"Merchant: {transaction['merchant']} | "
        f"State: {transaction['state']} | "
        f"Risk: {transaction['customer_risk_profile']} | "
        f"Fraud History: {transaction['fraud_history_count']} | "
        f"Status: {transaction['card_status']}"
    )

    time.sleep(0.5)
