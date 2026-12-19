"""Match orchestrator: creates a game on the game-engine and drives it to
completion, pulling moves from agent HTTP services and/or a human at the
keyboard.

Usage:
    python arena.py agent-vs-agent --p1-url http://agent1:8100 --p2-url http://agent2:8100
    python arena.py human-vs-agent --agent-url http://agent:8100 --human-player P1

Run `python arena.py --help` for the full option list.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Optional

import httpx

DEFAULT_ENGINE_URL = "http://game-engine:8000"
REQUEST_TIMEOUT = 15.0
MAX_ILLEGAL_RETRIES = 3


@dataclass
class MatchResult:
    game_id: str
    status: str
    winner: Optional[str]
    forfeit_by: Optional[str]
    moves: list[dict]


def render_board(board: list[list[Optional[str]]]) -> str:
    symbols = {"P1": "X", "P2": "O", None: "."}
    lines = []
    for row in board:
        lines.append(" ".join(symbols[cell] for cell in row))
    lines.append(" ".join(str(c) for c in range(len(board[0]))))
    return "\n".join(lines)


def create_game(client: httpx.Client, engine_url: str) -> dict:
    resp = client.post(f"{engine_url}/games")
    resp.raise_for_status()
    return resp.json()


def submit_move(client: httpx.Client, engine_url: str, game_id: str, player: str, column: int) -> dict:
    resp = client.post(
        f"{engine_url}/games/{game_id}/moves",
        json={"player": player, "column": column},
    )
    if resp.status_code >= 400:
        raise httpx.HTTPStatusError(resp.text, request=resp.request, response=resp)
    return resp.json()


def ask_agent(client: httpx.Client, agent_url: str, state: dict, player: str) -> int:
    opponent = "P2" if player == "P1" else "P1"
    payload = {
        "game_id": state["game_id"],
        "player": player,
        "opponent": opponent,
        "board": state["board"],
        "valid_moves": state["valid_moves"],
    }
    resp = client.post(f"{agent_url}/move", json=payload, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    return resp.json()["column"]


def ask_human(state: dict, player: str) -> int:
    print(render_board(state["board"]))
    print(f"Your turn ({player}). Valid moves: {state['valid_moves']}")
    while True:
        raw = input(f"Column for {player}: ").strip()
        try:
            col = int(raw)
        except ValueError:
            print("Enter a column number.")
            continue
        if col not in state["valid_moves"]:
            print(f"{col} isn't a legal move right now.")
            continue
        return col


def run_match(
    engine_url: str,
    players: dict[str, tuple[str, Optional[str]]],
    log_file: Optional[str] = None,
    quiet: bool = False,
) -> MatchResult:
    """players maps "P1"/"P2" -> ("agent", agent_url) or ("human", None)."""
    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        state = create_game(client, engine_url)
        game_id = state["game_id"]
        moves_log: list[dict] = []

        while state["status"] == "in_progress":
            player = state["current_turn"]
            kind, url = players[player]

            illegal_attempts = 0
            while True:
                column = ask_agent(client, url, state, player) if kind == "agent" else ask_human(state, player)
                try:
                    state = submit_move(client, engine_url, game_id, player, column)
                    moves_log.append({"player": player, "column": column})
                    break
                except httpx.HTTPStatusError as exc:
                    illegal_attempts += 1
                    if not quiet:
                        print(f"[arena] {player} tried an illegal move ({column}): {exc}")
                    if illegal_attempts >= MAX_ILLEGAL_RETRIES:
                        other = "P2" if player == "P1" else "P1"
                        result = MatchResult(
                            game_id=game_id,
                            status="forfeit",
                            winner=other,
                            forfeit_by=player,
                            moves=moves_log,
                        )
                        _write_log(log_file, result)
                        if not quiet:
                            print(f"[arena] {player} forfeits after {illegal_attempts} illegal moves. {other} wins.")
                        return result

            if not quiet:
                print(render_board(state["board"]))
                print(f"-> {player} played column {column}\n")

        result = MatchResult(
            game_id=game_id,
            status=state["status"],
            winner=state.get("winner"),
            forfeit_by=None,
            moves=moves_log,
        )
        _write_log(log_file, result)
        if not quiet:
            if result.status == "won":
                print(f"[arena] {result.winner} wins!")
            else:
                print("[arena] draw.")
        return result


def _write_log(log_file: Optional[str], result: MatchResult) -> None:
    if not log_file:
        return
    with open(log_file, "w") as f:
        json.dump(
            {
                "game_id": result.game_id,
                "status": result.status,
                "winner": result.winner,
                "forfeit_by": result.forfeit_by,
                "moves": result.moves,
            },
            f,
            indent=2,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine-url", default=DEFAULT_ENGINE_URL, help="Game engine base URL")
    parser.add_argument("--log-file", default=None, help="Write a JSON match transcript here")
    parser.add_argument("--quiet", action="store_true", help="Suppress per-move board printing")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    avp = subparsers.add_parser("agent-vs-agent", help="Two agent services play each other")
    avp.add_argument("--p1-url", required=True, help="Base URL of the agent playing P1")
    avp.add_argument("--p2-url", required=True, help="Base URL of the agent playing P2")

    hvp = subparsers.add_parser("human-vs-agent", help="You play against one agent service")
    hvp.add_argument("--agent-url", required=True, help="Base URL of the agent you're playing against")
    hvp.add_argument("--human-player", choices=["P1", "P2"], default="P1", help="Which side you play")

    args = parser.parse_args()

    if args.mode == "agent-vs-agent":
        players = {"P1": ("agent", args.p1_url), "P2": ("agent", args.p2_url)}
    else:
        agent_player = "P2" if args.human_player == "P1" else "P1"
        players = {args.human_player: ("human", None), agent_player: ("agent", args.agent_url)}

    result = run_match(args.engine_url, players, log_file=args.log_file, quiet=args.quiet)
    sys.exit(0 if result.status in ("won", "draw") else 1)


if __name__ == "__main__":
    main()
