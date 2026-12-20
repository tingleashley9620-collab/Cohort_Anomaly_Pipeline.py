import os
import json
import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

SEED = 108
BASE_DIR = "data"
BRONZE_DIR = os.path.join(BASE_DIR, "BRONZE")
GOLD_DIR = os.path.join(BASE_DIR, "GOLD")

os.makedirs(BRONZE_DIR, exist_ok=True)
os.makedirs(GOLD_DIR, exist_ok=True)
random.seed(SEED)
np.random.seed(SEED)

def generate_bronze_transactions(n_orders: int = 18000) -> pd.DataFrame:
    start_date = datetime(2025, 1, 1)
    channels = ["Online", "Mobile App", "In-Store"]
    regions = ["Dallas-Fort Worth", "Houston", "Austin", "San Antonio"]
    statuses = ["Delivered", "Delivered", "Delivered", "In Transit", "Returned"]
    
    # Fixed indentation here
    cust_meta = {
        cid: (start_date + timedelta(days=int(off)), float(prop), str(reg))
        for cid, off, prop, reg in zip(
            range(1000, 5501),
            np.random.normal(loc=90, scale=30, size=4501),
            np.random.uniform(low=0.5, high=1.0, size=4501),
            np.random.choice(regions, size=4501),
        )
    }

    rows = []
    for i in range(1, n_orders + 1):
        order_id = f"ORD-{100000 + i}"
        cid_num = random.randint(1000, 5500)
        customer_id = f"CUST-{cid_num}"
        
        # Unpack customer metadata (signup date, spending propensity, home region)
        signup_date, propensity, home_region = cust_meta[cid_num]
        
        channel = random.choices(channels, weights=[0.50, 0.35, 0.15])[0]
        # 85% chance the order happens in the customer's home region
        region = home_region if random.random() < 0.85 else random.choice(regions)
        status = random.choice(statuses)
        
        # Generate order date after signup date and calculate order amount
        order_dt = signup_date + timedelta(days=random.randint(0, 365))
        order_date_str = order_dt.strftime("%Y-%m-%d")
        amount = round(random.uniform(15.0, 250.0) * propensity, 2)

        # --- Inject realistic Bronze-layer anomalies ---
        # 1. Corrupt dates (2% chance of mixed formats or invalid strings)
        if random.random() < 0.02:
            order_date_str = random.choice(["2025/13/45", "INVALID_DATE", order_dt.strftime("%m-%d-%Y"), None])
            
        # 2. Inconsistent casing and whitespace on text columns (5% chance)
        if random.random() < 0.05:
            channel = f"  {channel.lower()} "
            status = status.upper()
            
        # 3. Missing or negative amounts (1.5% chance)
        if random.random() < 0.015:
            amount = random.choice([None, -amount])

        rows.append({
            "order_id": order_id,
            "customer_id": customer_id,
            "order_date": order_date_str,
            "channel": channel,
            "region": region,
            "status": status,
            "order_amount": amount,
            "ingested_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    df = pd.DataFrame(rows)

    # 4. Inject ~2% duplicate records to simulate replay/retry ingestion issues
    duplicates = df.sample(frac=0.02, random_state=SEED)
    df = pd.concat([df, duplicates], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)

    return df

if __name__ == "__main__":
    bronze_df = generate_bronze_transactions(18000)
    output_path = os.path.join(BRONZE_DIR, "bronze_transactions.csv")
    bronze_df.to_csv(output_path, index=False)
    print(f"Saved {len(bronze_df):,} rows to {output_path}")
