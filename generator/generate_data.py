"""Generate a synthetic SKU catalog, carton catalog, rate card and six months of parcel orders.

All values are invented. Seeded, so the output is identical on every run.

    python generator/generate_data.py
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 314
OUT = Path(__file__).resolve().parents[1] / "data"

# category: (count, dims range in inches (l,w,h lo/hi), density lb per cubic inch, price range, margin %)
CATEGORIES = {
    "Fasteners":        (220, ((2, 6), (1.5, 4), (0.5, 2)),   0.0120, (2, 18),   0.42),
    "Hardware":         (260, ((3, 10), (2, 6), (1, 3)),      0.0060, (4, 35),   0.38),
    "Electrical":       (200, ((3, 12), (2, 8), (1, 4)),      0.0040, (5, 60),   0.36),
    "Plumbing":         (180, ((4, 18), (3, 8), (2, 6)),      0.0035, (6, 90),   0.35),
    "Paint Sundries":   (140, ((6, 18), (3, 10), (2, 8)),     0.0022, (4, 40),   0.40),
    "Hand Tools":       (160, ((6, 24), (2, 8), (1, 4)),      0.0050, (8, 80),   0.37),
    "Lawn & Garden":    (150, ((10, 36), (6, 16), (4, 14)),   0.0012, (10, 120), 0.33),
    "Housewares":       (170, ((6, 20), (6, 14), (3, 12)),    0.0010, (6, 70),   0.39),
    "Outdoor Living":   (70,  ((20, 52), (12, 30), (8, 24)),  0.0007, (40, 300), 0.30),
    "Storage":          (90,  ((14, 32), (10, 20), (6, 16)),  0.0005, (12, 90),  0.34),
}

BOXES = [  # code, inner L x W x H (in), unit cost
    ("B06", 6, 4, 4, 0.32), ("B08", 8, 6, 4, 0.41), ("B10", 10, 8, 6, 0.58),
    ("B12", 12, 10, 8, 0.79), ("B14", 14, 12, 10, 1.02), ("B16", 16, 12, 12, 1.21),
    ("B18", 18, 14, 12, 1.44), ("B20", 20, 16, 14, 1.78), ("B24", 24, 18, 16, 2.31),
    ("B30", 30, 20, 18, 3.05), ("B36", 36, 24, 20, 4.10),
]


def rate_card() -> pd.DataFrame:
    rows = []
    for zone in range(2, 9):
        for lb in range(1, 151):
            base = 7.40 + 0.30 * (zone - 2) + lb * (0.36 + 0.06 * (zone - 2)) - 0.0006 * lb ** 2
            rows.append({"zone": zone, "weight_lb": lb, "base_rate": round(max(base, 7.40), 2)})
    return pd.DataFrame(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(exist_ok=True)

    skus = []
    n = 0
    for cat, (count, dims, density, (plo, phi), margin) in CATEGORIES.items():
        for _ in range(count):
            n += 1
            l, w, h = (round(rng.uniform(lo, hi), 1) for lo, hi in dims)
            weight = round(max(0.1, l * w * h * density * rng.lognormal(0, 0.25)), 2)
            price = round(float(np.exp(rng.uniform(np.log(plo), np.log(phi)))), 2)
            cost = round(price * (1 - margin * rng.uniform(0.8, 1.2)), 2)
            skus.append({"sku": f"SKU{n:05d}", "category": cat, "description": f"{cat} item {n}",
                         "length_in": l, "width_in": w, "height_in": h, "weight_lb": weight,
                         "unit_price": price, "unit_cost": cost,
                         "pack_minutes": round(rng.uniform(0.6, 1.4) + 0.02 * l, 2)})
    skus = pd.DataFrame(skus)

    customers = pd.DataFrame({
        "customer_id": [f"C{i:04d}" for i in range(1, 501)],
        "zone": rng.choice(range(2, 9), size=500, p=[0.08, 0.16, 0.22, 0.2, 0.16, 0.1, 0.08]),
        "channel": rng.choice(["Store replenishment", "Ship to home", "Contractor"], size=500, p=[0.5, 0.35, 0.15]),
    })

    # popularity: long tail, and bulky items sell less often by parcel
    volume = skus.length_in * skus.width_in * skus.height_in
    pop = rng.lognormal(0, 1.3, len(skus)) / np.sqrt(volume)
    pop = (pop / pop.sum()).to_numpy()

    orders = []
    start = date(2026, 1, 5)
    oid = 0
    for day in range(182):
        d = start + timedelta(days=day)
        if d.weekday() >= 5:
            continue
        for _ in range(rng.poisson(260)):
            oid += 1
            cust = customers.iloc[rng.integers(0, len(customers))]
            sku_idx = rng.choice(len(skus), p=pop)
            # buyers order cheap items in multiples, but not always enough to cover freight
            price = skus.unit_price.iat[sku_idx]
            qty = int(np.clip(np.round(rng.lognormal(np.log(max(1.0, 55 / price)), 0.8)), 1, 24))
            orders.append({"order_id": f"P{oid:07d}", "order_date": d.isoformat(),
                           "customer_id": cust.customer_id, "sku": skus.sku.iat[sku_idx], "qty": qty})
    orders = pd.DataFrame(orders)

    skus.to_csv(OUT / "sku_catalog.csv", index=False)
    pd.DataFrame(BOXES, columns=["box_code", "length_in", "width_in", "height_in", "box_cost"]).to_csv(OUT / "box_catalog.csv", index=False)
    rate_card().to_csv(OUT / "rate_card.csv", index=False)
    customers.to_csv(OUT / "customers.csv", index=False)
    orders.to_csv(OUT / "parcel_orders.csv", index=False)
    print(f"{len(skus)} SKUs, {len(BOXES)} boxes, {len(customers)} customers, {len(orders):,} single-line parcel orders")


if __name__ == "__main__":
    main()
