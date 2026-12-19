from fastapi import FastAPI, HTTPException

from . import store
from .engine import InvalidMoveError
from .models import ErrorResponse, GameState, MoveRequest, MoveResult, ValidMovesResponse

app = FastAPI(
    title="Connect Four Game Engine",
    description="Authoritative rules engine. Agents and the arena talk to this over REST; "
    "the MCP server wraps the same API as tools.",
    version="1.0.0",
)


def _to_state(game) -> GameState:
    last_move = None
    if game.moves:
        m = game.moves[-1]
        last_move = MoveResult(player=m.player, column=m.column, row=m.row)
    return GameState(
        game_id=game.game_id,
        board=game.board.as_list(),
        current_turn=game.current_turn,
        status=game.status,
        winner=game.winner,
        last_move=last_move,
        valid_moves=game.board.valid_moves() if game.status == "in_progress" else [],
    )


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/games", response_model=GameState)
def create_game():
    game = store.create_game()
    return _to_state(game)


@app.get(
    "/games/{game_id}",
    response_model=GameState,
    responses={404: {"model": ErrorResponse}},
)
def get_game(game_id: str):
    game = store.get_game(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail=f"no game with id {game_id}")
    return _to_state(game)


@app.get(
    "/games/{game_id}/valid_moves",
    response_model=ValidMovesResponse,
    responses={404: {"model": ErrorResponse}},
)
def get_valid_moves(game_id: str):
    game = store.get_game(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail=f"no game with id {game_id}")
    return ValidMovesResponse(valid_moves=game.board.valid_moves())


@app.post(
    "/games/{game_id}/moves",
    response_model=GameState,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
def make_move(game_id: str, move: MoveRequest):
    with store.lock():
        game = store.get_game(game_id)
        if game is None:
            raise HTTPException(status_code=404, detail=f"no game with id {game_id}")
        try:
            game.apply_move(move.player, move.column)
        except InvalidMoveError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return _to_state(game)
