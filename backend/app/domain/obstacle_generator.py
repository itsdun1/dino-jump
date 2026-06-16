"""Obstacle generation: random (optionally seeded) and a deterministic fixed layout."""
from __future__ import annotations

import random

from .models import Obstacle


def generate_obstacles(
    count: int,
    max_width: int,
    min_gap: int,
    max_gap: int,
    initial_x: int,
    seed: int | None = None,
) -> list[Obstacle]:
    """Generate `count` obstacles spaced left->right.

    Each obstacle has width in 1..max_width; the gap (empty units) between the
    end of one obstacle and the start of the next is in min_gap..max_gap.
    """
    rng = random.Random(seed)
    obstacles: list[Obstacle] = []
    x = initial_x
    for i in range(count):
        width = rng.randint(1, max_width)
        obstacles.append(Obstacle(id=i + 1, x=x, width=width))
        gap = rng.randint(min_gap, max_gap)
        x = x + width + gap
    return obstacles


# (width, gap_after) — a hand-picked deterministic course covering all widths,
# with comfortable gaps (>= 4) so each obstacle is independently jumpable.
FIXED_LAYOUT: list[tuple[int, int]] = [
    (1, 5), (2, 4), (3, 6), (1, 4), (2, 5),
    (3, 4), (1, 6), (2, 4), (1, 5), (3, 5),
    (2, 6), (1, 4), (3, 5), (2, 4), (1, 6),
]


def generate_fixed_obstacles(count: int, initial_x: int) -> list[Obstacle]:
    """A reproducible obstacle course (loops FIXED_LAYOUT if count exceeds it)."""
    obstacles: list[Obstacle] = []
    x = initial_x
    for i in range(count):
        width, gap = FIXED_LAYOUT[i % len(FIXED_LAYOUT)]
        obstacles.append(Obstacle(id=i + 1, x=x, width=width))
        x = x + width + gap
    return obstacles
