# Connect Four agent-building exercise

A practice environment for designing AI agents. The Connect Four rules
engine, referee, and deployment scaffolding are already built; the exercise
is to build an agent that plugs into it - choosing your own framework,
model, tools, and (optionally) orchestration/MCP/skills patterns - and ship
it as a Docker container.

See [docs/EXERCISE.md](docs/EXERCISE.md) for the actual exercise,
[docs/AGENT_CONTRACT.md](docs/AGENT_CONTRACT.md) for the exact interface
your agent must implement, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
for how the pieces fit together.

## Quickstart

```bash
docker compose up -d
```

This builds and starts the game engine, its MCP wrapper, and two copies of
the reference (random-move) agent. **Run this first** - `arena` only needs
to be running when you actually run a match, but the agents it talks to
(`agent-reference-a`/`b`, or your own) need to already be up, or you'll get
a DNS error (`Name or service not known`) because the container the arena
is trying to reach doesn't exist yet.

Then play one match between the two reference agents:

```bash
docker compose run --rm arena agent-vs-agent \
  --p1-url http://agent-reference-a:8100 \
  --p2-url http://agent-reference-b:8100
```

To play against an agent yourself:

```bash
docker compose run --rm -it arena human-vs-agent \
  --agent-url http://agent-reference-a:8100 \
  --human-player P1
```

## Layout

| path | what it is |
|---|---|
| `game-engine/` | REST API and rules engine - the referee. Source of truth for board state. |
| `game-engine-mcp/` | The same engine exposed as MCP tools, for agents that want to pull state / push moves themselves instead of being handed a board. |
| `agent_template/` | Copy this to build your own agent. Implements the `/move` contract with a random-move reference implementation. |
| `arena/` | CLI that runs one match - agent vs. agent, or human vs. agent. |
| `docs/` | The exercise write-up, the agent contract spec, and the architecture doc. |

## Building your own agent

```bash
cp -r agent_template agents/<your-name>
```

Then edit `choose_move()` in `agents/<your-name>/agent.py`, add it to
`docker-compose.yml` as its own service (copy one of the
`agent-reference-*` blocks), and run `docker compose up --build`.

Full instructions: [docs/EXERCISE.md](docs/EXERCISE.md).
