# Agent template

Copy this directory to start your own agent:

```bash
cp -r agent_template agents/my-agent
cd agents/my-agent
```

Then edit `choose_move()` in `agent.py`. Everything else - the FastAPI
scaffolding, the `/move` and `/healthz` routes, the Dockerfile - can stay as
is unless your framework needs something different (e.g. a different base
image, extra system packages, a model API key passed through as an env var).

## The contract

Your agent is an HTTP service. The arena (or a human-vs-agent session) calls
it once per turn:

**`POST /move`**

Request body:

```json
{
  "game_id": "b3f1...",
  "player": "P1",
  "opponent": "P2",
  "board": [[null, null, null, null, null, null, null], "...5 more rows..."],
  "valid_moves": [0, 1, 2, 3, 4, 5, 6]
}
```

- `board` is 6 rows x 7 columns, row `0` is the top of the board, row `5` is
  the bottom. Cells are `"P1"`, `"P2"`, or `null`.
- `valid_moves` is the list of column indices you're allowed to play.

Response body:

```json
{"column": 3}
```

Return a column from `valid_moves`. An illegal or slow response is treated
as a forfeit by the arena - see `docs/AGENT_CONTRACT.md` for exact
timeout/error handling.

**`GET /healthz`** - should return `200 {"status": "ok", ...}`. Compose uses
this to know your container is up before the arena starts calling it.

## Picking a framework

The contract doesn't care what's inside `choose_move()`. Options to
consider for the exercise:

- **Plain Python / rules engine** - minimax, alpha-beta pruning, heuristics.
  No LLM needed; good for learning the game-tree side of agent design.
- **Claude Agent SDK / raw Anthropic client** - hand the board to Claude,
  optionally give it tools (e.g. a `check_win` tool, or the MCP tools
  exposed by `game-engine-mcp`) and let it reason about the move.
- **LangGraph / CrewAI / AutoGen** - build a small graph or crew (e.g. one
  node analyzes threats, another picks the move) - good for practicing
  agent orchestration patterns on a problem small enough to reason about by
  hand.
- **MCP client instead of the push contract** - rather than waiting for the
  arena to hand you `board`, connect directly to `game-engine-mcp` as an
  MCP client and pull state / push moves yourself. See
  `docs/ARCHITECTURE.md`.

Whatever you pick, keep the `/move` contract as the outer shell so the arena
and your teammates' agents can still play against you.
