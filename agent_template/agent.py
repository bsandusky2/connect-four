"""Reference Connect Four agent.

This is the minimum viable agent: it implements the HTTP contract the arena
expects (see docs/AGENT_CONTRACT.md) and plays a legal random move. It's
intentionally dumb - your job is to replace `choose_move()` with something
smarter, using whatever agent framework you pick (LangGraph, CrewAI,
AutoGen, the Claude Agent SDK, a raw Anthropic client with tool use, ...).

The contract itself doesn't care how you decide a move - only that you
answer POST /move with a legal column within a reasonable time.
"""
import os
import random

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Connect Four Agent")

PLAYER_NAME = os.environ.get("AGENT_NAME", "random-agent")


class MoveContext(BaseModel):
    game_id: str
    player: str  # "P1" or "P2" - which side you're playing
    opponent: str
    board: list[list[str | None]]  # 6 rows x 7 cols, row 0 = top, row 5 = bottom
    valid_moves: list[int]  # legal column indices (0-6)


class MoveChoice(BaseModel):
    column: int


@app.get("/healthz")
def healthz():
    return {"status": "ok", "agent": PLAYER_NAME}


def choose_move(ctx: MoveContext) -> int:
    """Decide which column to drop a piece into.

    TODO (this is the whole exercise): replace this with real decision
    logic. Some starting points, roughly in order of ambition:

      1. Rules-based: win if you can, block if the opponent can win next
         turn, otherwise prefer the center column.
      2. Search-based: minimax / alpha-beta over `ctx.board`.
      3. LLM-based: hand `ctx.board` to an LLM (e.g. via the Anthropic API
         or the Claude Agent SDK) and ask it to pick a column, optionally
         giving it tools to inspect the board or call out to a search
         helper.
      4. Orchestrated: split "analyze the position" and "pick a move" into
         separate agents/skills and have one call the other (agent
         orchestration / sub-agents).
      5. MCP-driven: instead of relying on the board the arena hands you,
         connect to the `game-engine-mcp` service as an MCP client and
         pull game state / push moves yourself (see
         docs/ARCHITECTURE.md for the MCP tool list). That turns this
         agent from "reactive" (arena pushes board, you respond) into
         "autonomous" (you pull state and act on your own schedule) -
         useful if you want your agent to run its own loop instead of
         waiting on the arena.
    """
    return random.choice(ctx.valid_moves)


@app.post("/move", response_model=MoveChoice)
def move(ctx: MoveContext) -> MoveChoice:
    column = choose_move(ctx)
    if column not in ctx.valid_moves:
        # Guard against bugs in your own choose_move(): never return an
        # illegal move, since the arena will treat that as a forfeit.
        column = random.choice(ctx.valid_moves)
    return MoveChoice(column=column)
