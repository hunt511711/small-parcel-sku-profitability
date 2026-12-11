"""Rate a parcel on a synthetic zone/weight rate card.

Rules follow the common pattern of US parcel carriers, with invented numbers:
billable weight is the greater of actual and dimensional weight, rounded up to
the next pound, and large or heavy parcels pay an additional-handling charge.
"""
from __future__ import annotations

import math

import pandas as pd

DIM_DIVISOR = 139           # cubic inches per pound
FUEL_SURCHARGE = 0.155      # share of base rate
ADDL_HANDLING = 18.50       # longest side > 48 in, or second side > 30 in, or > 50 lb
RESIDENTIAL = 5.10          # not used for store deliveries, kept for completeness


def dim_weight(l: float, w: float, h: float) -> float:
    return l * w * h / DIM_DIVISOR


def billable_weight(actual_lb: float, l: float, w: float, h: float) -> int:
    return max(1, math.ceil(max(actual_lb, dim_weight(l, w, h))))


def needs_additional_handling(actual_lb: float, l: float, w: float, h: float) -> bool:
    sides = sorted((l, w, h), reverse=True)
    return sides[0] > 48 or sides[1] > 30 or actual_lb > 50


class RateCard:
    """Base rates by zone (2-8) and billable pound (1-150)."""

    def __init__(self, table: pd.DataFrame):
        self._rates = table.set_index(["zone", "weight_lb"])["base_rate"].to_dict()
        self._max_lb = int(table["weight_lb"].max())

    def base(self, zone: int, lb: int) -> float:
        return self._rates[(zone, min(lb, self._max_lb))]

    def cost(self, zone: int, actual_lb: float, l: float, w: float, h: float) -> dict:
        lb = billable_weight(actual_lb, l, w, h)
        base = self.base(zone, lb)
        fuel = base * FUEL_SURCHARGE
        handling = ADDL_HANDLING if needs_additional_handling(actual_lb, l, w, h) else 0.0
        return {"billable_lb": lb, "dim_driven": dim_weight(l, w, h) > actual_lb,
                "base": round(base, 2), "fuel": round(fuel, 2), "handling": handling,
                "total": round(base + fuel + handling, 2)}
