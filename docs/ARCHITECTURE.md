# Architecture

```
game-engine (:8000, FastAPI REST)
  - source of truth: board state, turns, win/draw
  - called over REST by both of the below

  called by -> game-engine-mcp (:8001, FastMCP over streamable-HTTP)
                 - wraps the same 4 operations as MCP tools
                 - called by -> an MCP-client agent (stretch goal, see below)

  called by -> arena (CLI orchestrator, one-shot - not a persistent service)
                 - creates a game, then alternates asking each side for a move
                 - calls agents over REST (POST /move) and/or prompts a human

                 arena calls -> agent-reference-a, agent-reference-b, your-agent
                                   (FastAPI services implementing POST /move)
```

## Services

- **`game-engine/`** - the only component that knows the rules. A FastAPI
  REST service holding games in memory (`POST /games`, `GET
  /games/{id}`, `POST /games/{id}/moves`). Stateless agents and the arena
  all treat it as the referee.
- **`game-engine-mcp/`** - the same four operations (`create_game`,
  `get_game_state`, `get_valid_moves`, `make_move`) exposed as MCP tools
  over streamable-HTTP (`/mcp`). It's a thin proxy - every call just makes
  the matching REST call against `game-engine`. This is the piece to use if
  you want to practice building an agent that calls MCP tools directly
  rather than being handed a board by the arena.
- **`agent_template/`** - the contract every agent implements: `POST
  /move`. Copy this directory per agent (see its README). The shipped
  reference agent just plays a random legal move - it exists to prove the
  wiring works, not as a baseline to beat by much.
- **`arena/`** - a one-shot CLI (not a persistent service) that creates a
  game, then alternates asking each side for a move until the game ends. It
  supports `agent-vs-agent` (two agent URLs) and `human-vs-agent` (one
  agent URL, you type columns at a prompt). It also writes a JSON match
  transcript if you pass `--log-file`.

## Two ways to build an agent

**1. Reactive (what the reference agent does).** The arena pushes you the
board on every turn via `POST /move`; you respond with a column. This is
the simplest pattern and works with literally any framework or language -
your agent just needs to answer one HTTP call. Use this unless you have a
specific reason not to.

**2. Autonomous / MCP-driven (stretch goal).** Your agent connects to
`game-engine-mcp` as an MCP client, calls `get_game_state` to see if it's
its turn, and calls `make_move` itself when ready - no arena required for
that half of the match. This is closer to how an agent framework would
actually integrate with external tools in production, and is worth trying
if your team wants to practice:

- **MCP** - writing an MCP client, not just a server.
- **Agent orchestration / sub-agents** - e.g. a "watcher" loop that polls
  `get_game_state` and hands the position to a separate "strategist" agent
  (maybe a different framework or model) that returns a move.
- **A2A-style coordination** - if two autonomous agents are both polling
  the same game, you have to think about who moves when without a central
  orchestrator telling them - a small-scale version of real agent-to-agent
  coordination problems.

You can mix the two: keep the `/move` HTTP contract as the outward-facing
shell (so the arena and teammates' agents can still play you), but have
`choose_move()` internally consult the MCP server for extra context (e.g.
re-deriving valid moves, or storing per-game scratch state) rather than
trusting only what the arena handed you.

## Extending this environment

- **Skills** - if your framework supports packaged skills/prompts (e.g. "if
  you can win in one move, do it" as a reusable skill rather than inline
  logic), this is a good small place to try that pattern.
- **Tournament / bracket play** - the arena only runs one match at a time
  by design (keeps the orchestration logic easy to read). If your team
  wants a round-robin across everyone's agents, that's a natural extension:
  a small script that calls `arena.py agent-vs-agent` once per pairing and
  aggregates the `--log-file` outputs.
- **A UI** - there's no web UI in this scaffold; `human-vs-agent` is a
  terminal prompt. Building a small board UI that calls the `game-engine`
  REST API directly is a reasonable stretch exercise, independent of agent
  design.
