"""Cost every parcel order, roll up profitability by SKU, and test fixes.

    python analysis/run_analysis.py

Writes output/order_costs.csv, output/sku_profitability.csv, docs/findings.md and
the charts in images/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parcel.box_fit import Box, best_box, pack_block  # noqa: E402
from parcel.rating import RateCard  # noqa: E402

DATA, OUT, DOCS = ROOT / "data", ROOT / "output", ROOT / "docs"
LABOR_PER_MIN = 0.42          # loaded pick-pack labor, $ per minute
LABEL_AND_DUNNAGE = 0.35      # per parcel
OWN_CARTON_FEE = 0.0          # item ships in its own carton


def load():
    skus = pd.read_csv(DATA / "sku_catalog.csv").set_index("sku")
    boxes = [Box(r.box_code, r.length_in, r.width_in, r.height_in, r.box_cost)
             for r in pd.read_csv(DATA / "box_catalog.csv").itertuples()]
    rates = RateCard(pd.read_csv(DATA / "rate_card.csv"))
    customers = pd.read_csv(DATA / "customers.csv").set_index("customer_id")
    orders = pd.read_csv(DATA / "parcel_orders.csv")
    return skus, boxes, rates, customers, orders


def cost_orders(orders, skus, boxes, rates, customers, box_policy="catalog", min_qty=None):
    """Return one costed row per order. box_policy='custom' sizes a box to the pack."""
    cache: dict[tuple, dict] = {}
    rows = []
    for o in orders.itertuples():
        s = skus.loc[o.sku]
        qty = o.qty if min_qty is None else max(o.qty, min_qty.get(o.sku, 1))
        zone = int(customers.at[o.customer_id, "zone"])
        key = (o.sku, qty, zone, box_policy)
        if key not in cache:
            dims = (s.length_in, s.width_in, s.height_in)
            block = pack_block(dims, qty)
            box = best_box(dims, qty, boxes) if box_policy == "catalog" else None
            if box is None:
                l, w, h = block                      # custom or own-carton: ship at pack size
                box_code, box_cost = ("CUSTOM", 0.35 + 0.004 * l * w * h ** 0.5) if box_policy == "custom" else ("OWN", OWN_CARTON_FEE)
            else:
                l, w, h, box_code, box_cost = box.length, box.width, box.height, box.code, box.cost
            weight = s.weight_lb * qty + 0.15
            rated = rates.cost(zone, weight, l, w, h)
            cache[key] = {"box_code": box_code, "box_cost": round(box_cost, 2), "carton_l": l, "carton_w": w, "carton_h": h,
                          "actual_lb": round(weight, 2), **{f"parcel_{k}": v for k, v in rated.items()},
                          "dim_excess_lb": max(0, rated["billable_lb"] - max(1, -(-weight // 1))),
                          "void_ratio": round(l * w * h / (s.length_in * s.width_in * s.height_in * qty), 2)}
        c = cache[key]
        revenue = qty * s.unit_price
        product = qty * s.unit_cost
        labor = s.pack_minutes * (1 + 0.15 * (qty - 1)) * LABOR_PER_MIN
        fulfill = c["parcel_total"] + c["box_cost"] + labor + LABEL_AND_DUNNAGE
        rows.append({"order_id": o.order_id, "sku": o.sku, "category": s.category, "qty": qty, "zone": zone,
                     "revenue": round(revenue, 2), "product_cost": round(product, 2),
                     "labor_cost": round(labor, 2), **c,
                     "fulfillment_cost": round(fulfill, 2),
                     "contribution": round(revenue - product - fulfill, 2)})
    return pd.DataFrame(rows, columns=None if rows else ["order_id", "sku", "contribution"])


def loss_driver(r) -> str:
    """Name the first cost that, if removed, explains the loss."""
    if r.handling > 0 and r.handling >= -r.contribution * 0.5:
        return "Oversize handling charge"
    if r.avg_ticket < 30:
        return "Order value too small"
    if r.avg_void_ratio > 2.2 and r.dim_excess_lb_share > 0.3:
        return "Box too big for the item"
    if r.dim_excess_lb_share > 0.3:
        return "Bulky, light item (dim weight)"
    return "Thin product margin"


def sku_rollup(costed: pd.DataFrame) -> pd.DataFrame:
    g = costed.groupby(["sku", "category"]).agg(
        orders=("order_id", "count"), units=("qty", "sum"), revenue=("revenue", "sum"),
        product_cost=("product_cost", "sum"), parcel_cost=("parcel_total", "sum"),
        box_cost=("box_cost", "sum"), labor_cost=("labor_cost", "sum"),
        contribution=("contribution", "sum"),
        losing_orders=("contribution", lambda x: (x < 0).sum()),
        handling=("parcel_handling", "sum"), dim_orders=("parcel_dim_driven", "sum"),
        billable_lb=("parcel_billable_lb", "sum"), dim_excess_lb=("dim_excess_lb", "sum"),
        avg_void_ratio=("void_ratio", "mean"),
    ).reset_index()
    g["price_increase_to_break_even"] = (-g.contribution / g.revenue).clip(lower=0)
    g["dim_excess_lb_share"] = g.dim_excess_lb / g.billable_lb
    g["margin_pct"] = g.contribution / g.revenue
    g["avg_ticket"] = g.revenue / g.orders
    g["handling_share"] = g.handling / g.parcel_cost
    g["dim_share"] = g.dim_orders / g.orders
    g["parcel_pct_of_revenue"] = g.parcel_cost / g.revenue
    g["loss_driver"] = [loss_driver(r) if r.contribution < 0 else "" for r in g.itertuples()]
    return g.sort_values("contribution")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    skus, boxes, rates, customers, orders = load()
    base = cost_orders(orders, skus, boxes, rates, customers)
    base.to_csv(OUT / "order_costs.csv", index=False)
    by_sku = sku_rollup(base)
    by_sku.round(4).to_csv(OUT / "sku_profitability.csv", index=False)

    losers = by_sku[by_sku.contribution < 0]
    total_loss = -losers.contribution.sum()

    # Scenario A: right-size cartons for the SKUs that lose money on dim weight
    dim_skus = set(losers.loc[losers.loss_driver == "Box too big for the item", "sku"])
    sub = orders[orders.sku.isin(dim_skus)]
    a_gain = (cost_orders(sub, skus, boxes, rates, customers, box_policy="custom").contribution.sum()
              - base[base.sku.isin(dim_skus)].contribution.sum())

    # Scenario B: sell small-ticket losers in multiples (minimum order of 3)
    small = set(losers.loc[losers.loss_driver == "Order value too small", "sku"])
    subb = orders[orders.sku.isin(small)]
    b_gain = (cost_orders(subb, skus, boxes, rates, customers, min_qty={s: 3 for s in small}).contribution.sum()
              - base[base.sku.isin(small)].contribution.sum())

    # Scenario C: move oversize SKUs off parcel to route trucks (assume $6.50 per unit freight allocation)
    big = set(losers.loc[losers.loss_driver == "Oversize handling charge", "sku"])
    bb = base[base.sku.isin(big)]
    c_gain = (bb.parcel_total + bb.box_cost + 0.35).sum() - (bb.qty * 6.50).sum()

    # Scenario D: bulky, light items - add a freight surcharge that just covers the loss
    bulky = losers[losers.loss_driver == "Bulky, light item (dim weight)"]
    d_gain = -bulky.contribution.sum()
    d_median = bulky.price_increase_to_break_even.median() if len(bulky) else 0.0

    summary = {
        "orders": len(base), "skus_sold": by_sku.sku.nunique(),
        "revenue": base.revenue.sum(), "product_cost": base.product_cost.sum(),
        "parcel_cost": base.parcel_total.sum(), "box_cost": base.box_cost.sum(),
        "labor_cost": base.labor_cost.sum(), "label_dunnage": LABEL_AND_DUNNAGE * len(base),
        "contribution": base.contribution.sum(), "losing_skus": len(losers), "total_loss": total_loss,
        "scenario_a": a_gain, "scenario_b": b_gain, "scenario_c": c_gain,
        "n_a": len(dim_skus), "n_b": len(small), "n_c": len(big),
        "scenario_d": d_gain, "n_d": len(bulky), "d_median": d_median,
    }
    pd.Series(summary).to_csv(OUT / "summary.csv", header=["value"])

    drivers = losers.groupby("loss_driver").agg(skus=("sku", "count"), loss=("contribution", lambda x: -x.sum()),
                                                orders=("orders", "sum")).sort_values("loss", ascending=False)
    top = losers.head(15)[["sku", "category", "orders", "avg_ticket", "parcel_pct_of_revenue", "contribution", "loss_driver"]].copy()
    top["avg_ticket"] = top.avg_ticket.map("${:,.2f}".format)
    top["parcel_pct_of_revenue"] = top.parcel_pct_of_revenue.map("{:.0%}".format)
    top["contribution"] = top.contribution.map("${:,.0f}".format)

    md = [
        "# Findings (synthetic data, 26 weeks)", "",
        f"- **{summary['orders']:,} parcel orders** across {summary['skus_sold']:,} SKUs brought in "
        f"${summary['revenue']:,.0f} of revenue and ${summary['contribution']:,.0f} of contribution after fulfillment.",
        f"- **{summary['losing_skus']} SKUs lose money** when shipped by parcel, ${total_loss:,.0f} in total.", "",
        "## Why they lose money", "", drivers.assign(loss=drivers.loss.map("${:,.0f}".format)).to_markdown(), "",
        "## What fixing it is worth", "",
        "| Action | SKUs | Contribution gained |", "|---|---:|---:|",
        f"| Right-size cartons for SKUs packed in oversized boxes | {len(dim_skus)} | ${a_gain:,.0f} |",
        f"| Sell small-ticket losers in packs of 3 | {len(small)} | ${b_gain:,.0f} |",
        f"| Move oversize SKUs from parcel to route trucks | {len(big)} | ${c_gain:,.0f} |",
        f"| Freight surcharge on bulky, light items (median {d_median:.0%} of price) | {len(bulky)} | ${d_gain:,.0f} |", "",
        "## Biggest individual losers", "", top.to_markdown(index=False), "",
    ]
    (DOCS / "findings.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
