import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from app.engine import Game, InvalidMoveError


def test_drop_stacks_pieces_in_column():
    game = Game(game_id="t1")
    game.apply_move("P1", 3)
    game.apply_move("P2", 3)
    assert game.board.grid[5][3] == "P1"
    assert game.board.grid[4][3] == "P2"


def test_turn_order_enforced():
    game = Game(game_id="t2")
    game.apply_move("P1", 0)
    with pytest.raises(InvalidMoveError):
        game.apply_move("P1", 1)


def test_full_column_rejected():
    game = Game(game_id="t3")
    for i in range(6):
        game.apply_move("P1" if i % 2 == 0 else "P2", 0)
    current = game.current_turn
    with pytest.raises(InvalidMoveError):
        game.apply_move(current, 0)


def test_horizontal_win():
    game = Game(game_id="t4")
    # P1 plays columns 0-3 on the bottom row, P2 plays elsewhere.
    for col, player in [(0, "P1"), (0, "P2"), (1, "P1"), (1, "P2"), (2, "P1"), (2, "P2"), (3, "P1")]:
        game.apply_move(player, col)
    assert game.status == "won"
    assert game.winner == "P1"


def test_vertical_win():
    game = Game(game_id="t5")
    for _ in range(3):
        game.apply_move("P1", 0)
        game.apply_move("P2", 1)
    game.apply_move("P1", 0)
    assert game.status == "won"
    assert game.winner == "P1"


def test_diagonal_win():
    game = Game(game_id="t6")
    # Build a diagonal for P1 at (5,0),(4,1),(3,2),(2,3), with P2 playing the
    # filler pieces needed underneath columns 1-3, respecting strict P1/P2
    # turn alternation throughout.
    moves = [
        ("P1", 0),
        ("P2", 1),
        ("P1", 1),
        ("P2", 2),
        ("P1", 4),
        ("P2", 2),
        ("P1", 2),
        ("P2", 3),
        ("P1", 5),
        ("P2", 3),
        ("P1", 6),
        ("P2", 3),
        ("P1", 3),
    ]
    for player, col in moves:
        game.apply_move(player, col)
    assert game.status == "won"
    assert game.winner == "P1"


def test_board_fills_to_completion():
    game = Game(game_id="t7")
    sequence = [
        3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4,
        1, 1, 1, 1, 1, 1, 5, 5, 5, 5, 5, 5, 0, 0, 0, 0, 0, 0,
        6, 6, 6, 6, 6, 6,
    ]
    for col in sequence:
        if game.status != "in_progress":
            break
        game.apply_move(game.current_turn, col)
    # Filling column-by-column with strict P1/P2 alternation is guaranteed to
    # end the game one way or another (it may produce a win before the board
    # is full) - the point of this test is that apply_move never raises.
    assert game.status in ("won", "draw")
