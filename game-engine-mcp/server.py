"""MCP server for the Connect Four game engine.

This exposes the same operations as the REST API, but as MCP tools, so any
MCP-aware agent framework can call them directly instead of hand-rolling
HTTP calls. It's a thin wrapper: the game engine REST API (service
`game-engine`) stays the single source of truth for game state.
"""
import os

import httpx
from mcp.server.fastmcp import FastMCP

GAME_ENGINE_URL = os.environ.get("GAME_ENGINE_URL", "http://game-engine:8000")
MCP_PORT = int(os.environ.get("PORT", "8001"))

mcp = FastMCP("connect-four-engine", host="0.0.0.0", port=MCP_PORT)


async def _engine_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=GAME_ENGINE_URL, timeout=10.0)


@mcp.tool()
async def create_game() -> dict:
    """Start a new Connect Four game. Returns the initial game state,
    including its game_id, which every other tool needs."""
    async with await _engine_client() as client:
        resp = await client.post("/games")
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def get_game_state(game_id: str) -> dict:
    """Get the current board, whose turn it is, and the game's status
    (in_progress / won / draw) for the given game_id."""
    async with await _engine_client() as client:
        resp = await client.get(f"/games/{game_id}")
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def get_valid_moves(game_id: str) -> list[int]:
    """List the column indices (0-6) that are legal to play right now."""
    async with await _engine_client() as client:
        resp = await client.get(f"/games/{game_id}/valid_moves")
        resp.raise_for_status()
        return resp.json()["valid_moves"]


@mcp.tool()
async def make_move(game_id: str, player: str, column: int) -> dict:
    """Drop a piece for `player` ("P1" or "P2") into `column` (0-6).
    Fails if it isn't that player's turn or the column is full/invalid.
    Returns the updated game state."""
    async with await _engine_client() as client:
        resp = await client.post(
            f"/games/{game_id}/moves", json={"player": player, "column": column}
        )
        if resp.status_code >= 400:
            return {"error": resp.json().get("detail", resp.text)}
        return resp.json()


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
