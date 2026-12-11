from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parcel.box_fit import Box, best_box, candidate_blocks, fits  # noqa: E402
from parcel.rating import RateCard, billable_weight, dim_weight, needs_additional_handling  # noqa: E402

BOXES = [Box("S", 8, 6, 4, 0.4), Box("M", 12, 10, 8, 0.8), Box("L", 24, 18, 16, 2.3)]


def test_item_fits_in_any_orientation():
    assert fits((3.5, 7.5, 5.5), BOXES[0])          # rotated to 7.5 x 5.5 x 3.5


def test_smallest_box_wins():
    assert best_box((5, 3, 2), 1, BOXES).code == "S"


def test_multi_unit_pack_uses_compact_grid():
    # 8 units of 3x3x1.5 fit as 2 x 2 x 2 in the small box, not as a tall stack
    assert best_box((3, 3, 1.5), 8, BOXES).code in {"S", "M"}
    assert min(b[0] * b[1] * b[2] for b in candidate_blocks((3.0, 3.0, 1.5), 8)) < 3.5 * 3.5 * 12.5


def test_no_box_returns_none():
    assert best_box((40, 10, 10), 1, BOXES) is None


def test_dim_weight_and_rounding():
    assert dim_weight(12, 10, 8) == pytest.approx(960 / 139)
    assert billable_weight(2.1, 12, 10, 8) == 7     # dim weight 6.9 rounds up to 7
    assert billable_weight(9.2, 12, 10, 8) == 10    # actual weight wins
    assert billable_weight(0.1, 4, 4, 2) == 1       # 1 lb minimum


def test_additional_handling_rules():
    assert needs_additional_handling(10, 49, 10, 10)
    assert needs_additional_handling(10, 40, 31, 10)
    assert needs_additional_handling(51, 20, 10, 10)
    assert not needs_additional_handling(10, 24, 18, 16)


def test_rate_card_totals():
    card = RateCard(pd.DataFrame({"zone": [2, 2], "weight_lb": [1, 2], "base_rate": [8.0, 9.0]}))
    r = card.cost(2, 1.5, 6, 4, 4)
    assert r["billable_lb"] == 2 and r["base"] == 9.0
    assert r["total"] == pytest.approx(9.0 * 1.155, abs=0.01)
