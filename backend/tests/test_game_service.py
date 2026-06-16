from app.config import Settings
from app.domain.models import Game, GameStatus, Obstacle
from app.services.game_service import GameService


def make_service(**overrides) -> GameService:
    return GameService(Settings(**overrides))


def single_obstacle_game(x: int, width: int, obstacle_count: int = 1, jump_max_ticks: int = 4,
                         **game_kwargs) -> Game:
    return Game(
        id="t",
        obstacles=[Obstacle(id=1, x=x, width=width)],
        obstacle_count=obstacle_count,
        jump_max_ticks=jump_max_ticks,
        obstacle_bonus=10,
        **game_kwargs,
    )


def test_jump_max_exceeds_widest_obstacle():
    # max airborne must be strictly greater than max obstacle width -> timing margin
    svc = make_service(refresh_interval_seconds=0.25, jump_margin_seconds=0.2, max_obstacle_width=3)
    game = svc.create_game()
    assert game.jump_max_ticks > 3  # 3 + ceil(0.2/0.25)=1 -> 4


def test_tick_moves_obstacles_and_scores():
    svc = make_service()
    game = single_obstacle_game(x=5, width=1)
    svc.advance_tick(game)
    assert game.obstacles[0].x == 4
    assert game.clock == 1
    assert game.score == 1  # distance only, not yet passed


def test_grounded_collision_ends_game():
    svc = make_service()
    game = single_obstacle_game(x=1, width=1)
    svc.advance_tick(game)  # obstacle reaches x=0 while grounded
    assert game.status == GameStatus.GAME_OVER


def test_short_duration_jump_lands_fast():
    # a 1-tick jump clears a width-1 obstacle then comes straight back down
    svc = make_service()
    game = single_obstacle_game(x=1, width=1, obstacle_count=5)
    assert svc.apply_jump(game, duration=1) is True
    assert game.dinosaur.y == 1
    svc.advance_tick(game)            # clears obstacle (airborne) ...
    assert game.status == GameStatus.PLAYING
    assert game.dinosaur.y == 0       # ... and is already grounded again
    assert game.jumping is False


def test_landing_on_obstacle_tail_is_collision():
    # jump too SHORT (1 tick) over a width-3 obstacle -> come down onto its end -> die
    svc = make_service()
    game = single_obstacle_game(x=1, width=3)
    assert svc.apply_jump(game, duration=1) is True
    svc.advance_tick(game)                 # obstacle at x=0, still airborne -> safe, then lands
    assert game.status == GameStatus.PLAYING
    assert game.dinosaur.y == 0            # landed
    svc.advance_tick(game)                 # obstacle end still over x=0, now grounded
    assert game.status == GameStatus.GAME_OVER


def test_jumping_too_early_over_obstacle_collides():
    # jump a tick too early: land before the obstacle arrives, get hit as it reaches x=0
    svc = make_service()
    game = single_obstacle_game(x=2, width=1)
    assert svc.apply_jump(game, duration=1) is True
    svc.advance_tick(game)                 # obstacle 2->1 (no overlap), jump ends, lands
    assert game.dinosaur.y == 0
    svc.advance_tick(game)                 # obstacle 1->0, grounded -> collision
    assert game.status == GameStatus.GAME_OVER


def test_agent_duration_jump_clears_width_three():
    svc = make_service()
    game = single_obstacle_game(x=1, width=3)
    assert svc.apply_jump(game, duration=3) is True
    for _ in range(4):
        svc.advance_tick(game)
        assert game.status != GameStatus.GAME_OVER
    assert game.status == GameStatus.WON


def test_held_jump_stays_until_release():
    svc = make_service()
    game = single_obstacle_game(x=20, width=1, obstacle_count=5, jump_max_ticks=6)
    assert svc.apply_jump(game) is True  # human press, no duration -> held
    svc.advance_tick(game)
    svc.advance_tick(game)
    assert game.dinosaur.y == 1          # still up while held
    svc.apply_release(game)              # key up
    svc.advance_tick(game)
    assert game.dinosaur.y == 0          # comes down after release
    assert game.jumping is False


def test_held_jump_capped_at_max_prevents_floating():
    svc = make_service()
    game = single_obstacle_game(x=50, width=1, obstacle_count=5, jump_max_ticks=4)
    svc.apply_jump(game)  # held, never released
    for _ in range(4):
        svc.advance_tick(game)
    assert game.dinosaur.y == 0   # forced down at jump_max_ticks even while held
    assert game.jumping is False


def test_jump_rejected_when_airborne():
    svc = make_service()
    game = single_obstacle_game(x=8, width=1)
    assert svc.apply_jump(game) is True
    assert svc.apply_jump(game) is False  # already airborne


def test_passed_bonus_applied_once():
    svc = make_service()
    game = single_obstacle_game(x=1, width=1, obstacle_count=5)
    svc.apply_jump(game, duration=1)
    for _ in range(5):
        svc.advance_tick(game)
    assert game.status == GameStatus.PLAYING
    assert game.obstacles_passed == 1
    assert game.score == 5 + 10  # distance (5 ticks) + single bonus (10)


def test_win_when_all_obstacles_passed():
    svc = make_service()
    game = Game(
        id="t",
        obstacles=[Obstacle(id=1, x=1, width=1), Obstacle(id=2, x=6, width=1)],
        obstacle_count=2,
        jump_max_ticks=4,
    )
    # jump (duration=width) the moment an obstacle is one step from the dino
    for _ in range(12):
        if game.dinosaur.y == 0:
            nxt = next((o for o in game.obstacles if o.x == 1 and not o.passed), None)
            if nxt:
                svc.apply_jump(game, duration=nxt.width)
        svc.advance_tick(game)
        if game.status != GameStatus.PLAYING:
            break
    assert game.status == GameStatus.WON
    assert game.obstacles_passed == 2
