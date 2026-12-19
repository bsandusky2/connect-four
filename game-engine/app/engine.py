"""Core Connect Four rules: board, moves, win/draw detection.

No I/O here on purpose - this module is plain data + logic so it's easy to
unit test and easy to reuse from both the REST API and (if you want) a
notebook or CLI.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

ROWS = 6
COLS = 7
Player = Literal["P1", "P2"]
Cell = Optional[Player]

_DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]


class InvalidMoveError(Exception):
    pass


@dataclass
class Move:
    player: Player
    column: int
    row: int


@dataclass
class Board:
    """6x7 Connect Four board. grid[row][col], row 0 = top, row ROWS-1 = bottom."""

    grid: list[list[Cell]] = field(
        default_factory=lambda: [[None] * COLS for _ in range(ROWS)]
    )

    def valid_moves(self) -> list[int]:
        return [c for c in range(COLS) if self.grid[0][c] is None]

    def is_full(self) -> bool:
        return len(self.valid_moves()) == 0

    def drop(self, player: Player, column: int) -> Move:
        if not (0 <= column < COLS):
            raise InvalidMoveError(f"column {column} is out of range 0-{COLS - 1}")
        for row in range(ROWS - 1, -1, -1):
            if self.grid[row][column] is None:
                self.grid[row][column] = player
                return Move(player=player, column=column, row=row)
        raise InvalidMoveError(f"column {column} is full")

    def winner_at(self, move: Move) -> bool:
        """Check whether the piece just placed at `move` completes 4 in a row."""
        player = move.player
        for dr, dc in _DIRECTIONS:
            count = 1
            count += self._count_direction(move.row, move.column, dr, dc, player)
            count += self._count_direction(move.row, move.column, -dr, -dc, player)
            if count >= 4:
                return True
        return False

    def _count_direction(self, row: int, col: int, dr: int, dc: int, player: Player) -> int:
        count = 0
        r, c = row + dr, col + dc
        while 0 <= r < ROWS and 0 <= c < COLS and self.grid[r][c] == player:
            count += 1
            r += dr
            c += dc
        return count

    def as_list(self) -> list[list[Cell]]:
        return [row[:] for row in self.grid]


GameStatus = Literal["in_progress", "won", "draw"]


@dataclass
class Game:
    game_id: str
    board: Board = field(default_factory=Board)
    current_turn: Player = "P1"
    status: GameStatus = "in_progress"
    winner: Optional[Player] = None
    moves: list[Move] = field(default_factory=list)

    def apply_move(self, player: Player, column: int) -> Move:
        if self.status != "in_progress":
            raise InvalidMoveError(f"game is already over (status={self.status})")
        if player != self.current_turn:
            raise InvalidMoveError(f"it is {self.current_turn}'s turn, not {player}'s")

        move = self.board.drop(player, column)
        self.moves.append(move)

        if self.board.winner_at(move):
            self.status = "won"
            self.winner = player
        elif self.board.is_full():
            self.status = "draw"
        else:
            self.current_turn = "P2" if player == "P1" else "P1"

        return move
