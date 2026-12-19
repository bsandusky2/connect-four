# Agent HTTP contract

Every agent is an HTTP service. The arena (or a human-vs-agent session)
calls it once per turn and expects a legal move back.

## `GET /healthz`

Returns `200` once your agent is ready to play. `docker-compose.yml` uses
this to gate startup - the arena won't be told to depend on it directly,
but you should still implement it so you (and teammates) can tell your
agent is up before a match starts.

Response:
```json
{"status": "ok"}
```

## `POST /move`

Request body:

```json
{
  "game_id": "b3f1c9de-...",
  "player": "P1",
  "opponent": "P2",
  "board": [
    [null, null, null, null, null, null, null],
    [null, null, null, null, null, null, null],
    [null, null, null, null, null, null, null],
    [null, null, null, null, null, null, null],
    [null, null, null, null, null, null, null],
    [null, null, null, "P1", null, null, null]
  ],
  "valid_moves": [0, 1, 2, 3, 4, 5, 6]
}
```

| field | type | meaning |
|---|---|---|
| `game_id` | string | the game this move belongs to |
| `player` | `"P1"` \| `"P2"` | which side you are playing |
| `opponent` | `"P1"` \| `"P2"` | the other side |
| `board` | 6x7 array | row `0` = top, row `5` = bottom. Cell is `"P1"`, `"P2"`, or `null` |
| `valid_moves` | array of ints | legal column indices (0-6) right now |

Response body:

```json
{"column": 3}
```

`column` must be one of `valid_moves`.

## Timeouts and illegal moves

- The arena calls `/move` with a 15 second timeout (`arena/arena.py:
  REQUEST_TIMEOUT`). A slow agent will error out the match.
- If your agent returns a column that isn't in `valid_moves`, the game
  engine rejects it (`409`) and the arena gives you up to
  `MAX_ILLEGAL_RETRIES` (3) attempts before declaring a forfeit and handing
  the win to your opponent. Don't rely on retries as part of your strategy
  - they exist to keep a buggy agent from hanging a match, not as a
  mulligan.

## Why push, not pull

The arena pushes the board to you on every turn rather than having you poll
for it. That keeps the contract framework-agnostic - your agent doesn't
need an MCP client, a webhook, or any particular async setup, just a single
HTTP handler. If you want your agent to be fully autonomous instead (pull
state, decide on its own schedule, call tools), see the MCP-driven pattern
in [ARCHITECTURE.md](ARCHITECTURE.md).
