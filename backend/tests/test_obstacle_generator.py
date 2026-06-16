from app.domain.obstacle_generator import generate_fixed_obstacles, generate_obstacles


def test_random_count_and_bounds():
    obstacles = generate_obstacles(count=15, max_width=3, min_gap=4, max_gap=7, initial_x=10, seed=1)
    assert len(obstacles) == 15
    for o in obstacles:
        assert 1 <= o.width <= 3
        assert o.height == 1
    # gaps between consecutive obstacles are within min_gap..max_gap
    for prev, nxt in zip(obstacles, obstacles[1:]):
        gap = nxt.x - (prev.x + prev.width)
        assert 4 <= gap <= 7


def test_seed_is_reproducible():
    a = generate_obstacles(15, 3, 4, 7, 10, seed=42)
    b = generate_obstacles(15, 3, 4, 7, 10, seed=42)
    assert [(o.x, o.width) for o in a] == [(o.x, o.width) for o in b]


def test_fixed_is_deterministic():
    a = generate_fixed_obstacles(15, 10)
    b = generate_fixed_obstacles(15, 10)
    assert len(a) == 15
    assert [(o.x, o.width) for o in a] == [(o.x, o.width) for o in b]
    for o in a:
        assert 1 <= o.width <= 3
