"""Synthetic Superstore-style data (same columns and quirks as the Kaggle file).

Used only when no real CSV is present, so the project always runs.
Has yearly seasonality (Nov/Dec peaks), steady growth, and discounts that destroy profit.
"""
import numpy as np
import pandas as pd

from .config import RANDOM_STATE

SUBCATS = {  # sub_category: (category, mean price, base margin)
    "Bookcases": ("Furniture", 350, 0.08), "Chairs": ("Furniture", 330, 0.12),
    "Furnishings": ("Furniture", 55, 0.28), "Tables": ("Furniture", 480, -0.05),
    "Appliances": ("Office Supplies", 120, 0.20), "Art": ("Office Supplies", 25, 0.25),
    "Binders": ("Office Supplies", 30, 0.30), "Envelopes": ("Office Supplies", 25, 0.40),
    "Fasteners": ("Office Supplies", 12, 0.30), "Labels": ("Office Supplies", 15, 0.43),
    "Paper": ("Office Supplies", 30, 0.43), "Storage": ("Office Supplies", 90, 0.10),
    "Supplies": ("Office Supplies", 45, -0.02), "Accessories": ("Technology", 85, 0.25),
    "Copiers": ("Technology", 1500, 0.38), "Machines": ("Technology", 600, 0.05),
    "Phones": ("Technology", 300, 0.15),
}
GEO = {  # region: [(state, city), ...]
    "West": [("California", "Los Angeles"), ("California", "San Francisco"), ("Washington", "Seattle")],
    "East": [("New York", "New York City"), ("Pennsylvania", "Philadelphia"), ("Massachusetts", "Boston")],
    "Central": [("Texas", "Houston"), ("Illinois", "Chicago"), ("Texas", "Dallas")],
    "South": [("Florida", "Miami"), ("Georgia", "Atlanta"), ("North Carolina", "Charlotte")],
}
REGION_W = {"West": 0.32, "East": 0.28, "Central": 0.23, "South": 0.17}
SEASON = {1: 0.60, 2: 0.55, 3: 0.95, 4: 0.80, 5: 0.82, 6: 0.85, 7: 0.82, 8: 0.85,
          9: 1.25, 10: 0.95, 11: 1.45, 12: 1.50}
DISCOUNTS = [0, 0, 0, 0, 0.1, 0.2, 0.2, 0.3, 0.4, 0.5, 0.7]


def generate_superstore(seed=RANDOM_STATE) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    products = []
    for sub, (cat, price, margin) in SUBCATS.items():
        for i in range(1, 9):
            products.append({
                "Product ID": f"{cat[:3].upper()}-{sub[:2].upper()}-{10000 + len(products)}",
                "Category": cat, "Sub-Category": sub, "Product Name": f"{sub} Model {i}-{rng.integers(100, 999)}",
                "price": price * rng.lognormal(0, 0.35), "margin": margin})
    prod = pd.DataFrame(products)

    first = ["Alex", "Maria", "John", "Priya", "Sam", "Lena", "Omar", "Chen", "Zoe", "Ravi"]
    last = ["Smith", "Garcia", "Patel", "Brown", "Lee", "Khan", "Ward", "Diaz", "Moore", "Cole"]
    customers = pd.DataFrame({
        "Customer ID": [f"CU-{1000 + i}" for i in range(600)],
        "Customer Name": [f"{rng.choice(first)} {rng.choice(last)}" for _ in range(600)],
        "Segment": rng.choice(["Consumer", "Corporate", "Home Office"], 600, p=[0.52, 0.30, 0.18])})

    rows, order_n = [], 0
    for year in range(2014, 2018):
        for month in range(1, 13):
            growth = 1 + 0.17 * (year - 2014) + 0.012 * (month - 1)
            n_orders = rng.poisson(95 * SEASON[month] * growth)
            for _ in range(n_orders):
                order_n += 1
                day = int(rng.integers(1, 29))
                odate = pd.Timestamp(year, month, day)
                sdate = odate + pd.Timedelta(days=int(rng.integers(2, 8)))
                cust = customers.iloc[int(rng.integers(0, len(customers)))]
                region = rng.choice(list(REGION_W), p=list(REGION_W.values()))
                state, city = GEO[region][int(rng.integers(0, len(GEO[region])))]
                ship = rng.choice(["Standard Class", "Second Class", "First Class", "Same Day"], p=[0.6, 0.2, 0.15, 0.05])
                for _ in range(int(rng.integers(1, 5))):
                    p = prod.iloc[int(rng.integers(0, len(prod)))]
                    qty = int(rng.integers(1, 8))
                    disc = float(rng.choice(DISCOUNTS))
                    sales = p.price * qty * (1 - disc)
                    # discounts above ~25% push margin negative
                    margin = p.margin - 0.9 * max(disc - 0.15, 0) + rng.normal(0, 0.05)
                    rows.append({
                        "Order ID": f"US-{year}-{100000 + order_n}", "Order Date": odate, "Ship Date": sdate,
                        "Ship Mode": ship, "Customer ID": cust["Customer ID"], "Customer Name": cust["Customer Name"],
                        "Segment": cust["Segment"], "Country": "United States", "City": city, "State": state,
                        "Postal Code": int(rng.integers(10000, 99999)), "Region": region,
                        "Product ID": p["Product ID"], "Category": p["Category"], "Sub-Category": p["Sub-Category"],
                        "Product Name": p["Product Name"], "Sales": round(sales, 2), "Quantity": qty,
                        "Discount": disc, "Profit": round(sales * margin, 2)})
    df = pd.DataFrame(rows)

    # Real-world mess: a few exact duplicate lines and some messy whitespace
    dup = df.sample(15, random_state=seed)
    df = pd.concat([df, dup], ignore_index=True)
    df.insert(0, "Row ID", np.arange(1, len(df) + 1))
    df.loc[df.sample(40, random_state=seed + 1).index, "Customer Name"] += "  "
    # Kaggle file stores dates as m/d/Y text
    for c in ("Order Date", "Ship Date"):
        df[c] = df[c].dt.strftime("%-m/%-d/%Y")
    return df
