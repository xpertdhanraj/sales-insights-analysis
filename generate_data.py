"""Generate a realistic (synthetic) e-commerce orders dataset.

The data is randomly generated with a fixed seed, so anyone can reproduce it.
It deliberately includes seasonality, regional differences and a few dirty
rows (duplicates, missing values, negative quantities) to practise cleaning.
"""
import os

import numpy as np
import pandas as pd

SEED = 7
CATALOG = {
    "Electronics": [("Wireless Earbuds", 45), ("Smartwatch", 120), ("Bluetooth Speaker", 60), ("Power Bank", 25), ("Laptop Stand", 35)],
    "Fashion": [("Denim Jacket", 55), ("Sneakers", 70), ("Cotton T-Shirt", 15), ("Leather Wallet", 30)],
    "Home & Kitchen": [("Coffee Maker", 85), ("Non-stick Pan", 40), ("Desk Lamp", 28), ("Storage Box Set", 22)],
    "Books": [("Python Crash Course", 32), ("Clean Code", 38), ("Atomic Habits", 18)],
    "Sports": [("Yoga Mat", 25), ("Dumbbell Set", 65), ("Running Shorts", 20)],
}
REGIONS = {"North": 0.30, "South": 0.25, "East": 0.20, "West": 0.25}
CHANNELS = {"Website": 0.55, "Mobile App": 0.35, "Marketplace": 0.10}
# Month multipliers: summer dip, strong Nov/Dec holiday season
SEASON = {1: 0.85, 2: 0.8, 3: 0.95, 4: 1.0, 5: 0.95, 6: 0.85, 7: 0.85, 8: 0.9, 9: 1.0, 10: 1.1, 11: 1.45, 12: 1.6}


def generate(n_days=730, start="2024-01-01", seed=SEED):
    rng = np.random.default_rng(seed)
    products = [(cat, name, price) for cat, items in CATALOG.items() for name, price in items]
    rows, order_id = [], 100000
    for day in pd.date_range(start, periods=n_days, freq="D"):
        growth = 1 + 0.25 * (day - pd.Timestamp(start)).days / 365  # ~25% yearly growth
        weekend = 1.25 if day.weekday() >= 5 else 1.0
        n_orders = rng.poisson(18 * SEASON[day.month] * growth * weekend)
        for _ in range(n_orders):
            order_id += 1
            cat, name, price = products[rng.integers(len(products))]
            discount = rng.choice([0, 0, 0, 0.1, 0.15, 0.2, 0.3] if day.month in (11, 12) else [0, 0, 0, 0, 0.05, 0.1])
            rows.append({
                "order_id": order_id,
                "order_date": day.date().isoformat(),
                "customer_id": f"C{rng.integers(1, 2500):05d}",
                "region": rng.choice(list(REGIONS), p=list(REGIONS.values())),
                "channel": rng.choice(list(CHANNELS), p=list(CHANNELS.values())),
                "category": cat,
                "product": name,
                "unit_price": round(price * rng.uniform(0.95, 1.05), 2),
                "quantity": int(rng.choice([1, 1, 1, 2, 2, 3, 4])),
                "discount": discount,
            })
    df = pd.DataFrame(rows)

    # Inject some realistic data-quality problems
    dirty = df.sample(frac=0.01, random_state=seed)
    df = pd.concat([df, dirty])  # duplicates
    df.loc[df.sample(frac=0.005, random_state=seed + 1).index, "region"] = np.nan
    df.loc[df.sample(frac=0.003, random_state=seed + 2).index, "quantity"] = -1
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    out = generate()
    out.to_csv("data/orders.csv", index=False)
    print(f"Wrote {len(out):,} rows to data/orders.csv")
