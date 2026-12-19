# Exercise

Goal: build an agent that plays Connect Four, using this environment as the
game/referee/deployment layer. The point isn't to win at Connect Four -
it's to practice the decisions that go into designing an agent: which
framework, which model, what tools, whether to orchestrate multiple
agents, and how to ship the result.

## Setup

```bash
docker compose up -d game-engine game-engine-mcp
cp -r agent_template agents/<your-name>
```

Edit `agents/<your-name>/agent.py` - specifically `choose_move()`. Read
[AGENT_CONTRACT.md](AGENT_CONTRACT.md) first so you know exactly what your
agent needs to accept and return.

## Suggested progression

You don't have to do these in order or do all of them - pick based on what
you want practice with.

1. **Make it legal and fast.** Before anything clever: does your agent
   always return a column from `valid_moves`, and does it respond well
   under the arena's 15s timeout? Test it standalone:
   ```bash
   docker compose up -d --build agents-<your-name>   # after adding it to docker-compose.yml
   docker compose run --rm arena human-vs-agent --agent-url http://agents-<your-name>:8100 --human-player P1
   ```
2. **Pick a framework and a model.** Rules-based, a local search
   (minimax/alpha-beta), or an LLM via whatever framework your team wants
   practice with (Claude Agent SDK, LangGraph, CrewAI, AutoGen, a raw
   Anthropic client with tool use, ...). If you're using Claude, see the
   `claude-api` skill in this repo's assistant tooling for model IDs and
   current tool-use patterns.
3. **Give it tools.** Even a rules-based agent benefits from naming its
   logic as tools (`find_winning_move`, `find_blocking_move`,
   `evaluate_position`) rather than one opaque function - especially if an
   LLM is going to be calling them.
4. **Try orchestration.** Split "analyze the board" and "pick a move" into
   two agents/sub-agents, or add a self-critique pass ("is this move safe,
   or does it let the opponent win next turn?") before committing to it.
5. **Try MCP end-to-end.** Instead of relying on the arena to push you the
   board, connect to `game-engine-mcp` as an MCP client and run your own
   loop. See [ARCHITECTURE.md](ARCHITECTURE.md#two-ways-to-build-an-agent).
6. **Deploy it.** Add your agent as a service in `docker-compose.yml`
   (copy one of the `agent-reference-*` blocks) and confirm `docker compose
   up --build` brings it up clean.

## Running matches

Agent vs. agent:
```bash
docker compose run --rm arena agent-vs-agent \
  --p1-url http://agents-alice:8100 \
  --p2-url http://agents-bob:8100 \
  --log-file /tmp/alice-vs-bob.json
```

Human vs. agent (needs `-it` for stdin):
```bash
docker compose run --rm -it arena human-vs-agent \
  --agent-url http://agents-alice:8100 \
  --human-player P1
```

## Running a mini tournament

The arena plays one match at a time on purpose. For a round-robin across
everyone's agents, write a small script that calls `arena.py
agent-vs-agent` once per pairing (swap who's P1/P2 across two runs to
cancel out first-move advantage) and collects the `--log-file` outputs for
comparison.

## What "done" looks like

- Your agent runs as its own container and never returns an illegal move
  or times out against the reference agent.
- You can explain the choices you made: why that framework, why that
  model (if any), what the tools do, and whether/why you used
  orchestration or MCP.
- Bonus: your agent beats `agent-reference-a` consistently (it's just
  picking randomly, so this is a low bar, but a good sanity check).
