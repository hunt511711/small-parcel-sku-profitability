"""Choose the smallest carton that fits a set of identical units.

Items are treated as rigid rectangular blocks. For a multi-unit pack, every grid
arrangement (nx x ny x nz units) that holds the quantity is considered, and every
orientation of each arrangement is tried against every carton. The carton with
the smallest volume wins.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import permutations

PADDING_IN = 0.5  # dunnage allowance on each dimension


@dataclass(frozen=True)
class Box:
    code: str
    length: float
    width: float
    height: float
    cost: float

    @property
    def volume(self) -> float:
        return self.length * self.width * self.height


@lru_cache(maxsize=None)
def candidate_blocks(dims: tuple[float, float, float], units: int) -> list[tuple[float, float, float]]:
    """Outer dimensions of every compact grid that holds `units` items, smallest first."""
    l, w, h = dims
    blocks = set()
    for nx in range(1, units + 1):
        for ny in range(1, units // nx + 2):
            nz = -(-units // (nx * ny))  # ceiling division
            if nx * ny * nz - units >= nx * ny:  # skip grids with a whole empty layer
                continue
            blocks.add((round(l * nx + PADDING_IN, 2), round(w * ny + PADDING_IN, 2), round(h * nz + PADDING_IN, 2)))
    return sorted(blocks, key=lambda b: b[0] * b[1] * b[2])


def pack_block(dims: tuple[float, float, float], units: int) -> tuple[float, float, float]:
    """The most compact grid for `units` items (used when no carton fits)."""
    return min(candidate_blocks(tuple(dims), units), key=lambda b: (b[0] * b[1] * b[2], max(b)))


def fits(block: tuple[float, float, float], box: Box) -> bool:
    inner = (box.length, box.width, box.height)
    return any(all(b <= i for b, i in zip(p, inner)) for p in permutations(block))


def best_box(dims: tuple[float, float, float], units: int, boxes: list[Box]) -> Box | None:
    """Smallest-volume carton that holds the units in some arrangement, or None."""
    blocks = candidate_blocks(tuple(dims), units)
    candidates = [b for b in boxes if any(fits(blk, b) for blk in blocks)]
    return min(candidates, key=lambda b: (b.volume, b.cost)) if candidates else None
