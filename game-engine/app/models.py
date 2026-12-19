from typing import Literal, Optional

from pydantic import BaseModel, Field

from .engine import COLS, ROWS, Cell, GameStatus, Player


class MoveRequest(BaseModel):
    player: Player
    column: int = Field(ge=0, lt=COLS)


class MoveResult(BaseModel):
    player: Player
    column: int
    row: int


class GameState(BaseModel):
    game_id: str
    board: list[list[Cell]]
    rows: int = ROWS
    cols: int = COLS
    current_turn: Player
    status: GameStatus
    winner: Optional[Player] = None
    last_move: Optional[MoveResult] = None
    valid_moves: list[int]


class ValidMovesResponse(BaseModel):
    valid_moves: list[int]


class ErrorResponse(BaseModel):
    detail: str
