"""In-memory game storage.

A classroom/practice engine doesn't need a database - games just need to
survive for the life of one match. Swap this for Redis/Postgres if you ever
need games to survive a restart.
"""
import threading
import uuid

from .engine import Game

_lock = threading.RLock()  # reentrant: make_move holds the lock across get+apply
_games: dict[str, Game] = {}


def create_game() -> Game:
    game = Game(game_id=str(uuid.uuid4()))
    with _lock:
        _games[game.game_id] = game
    return game


def get_game(game_id: str) -> Game | None:
    with _lock:
        return _games.get(game_id)


def lock():
    return _lock
