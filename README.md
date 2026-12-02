# checkers-tiny

A checkers (8x8 English draughts) engine in at most 4,096 bytes of Python 3.13,
standard library only, for make.fun's
[tiny-checkers-01-run-20261201](https://make.fun/bounty/tiny-checkers-01-run-20261201)
bounty.

The engine talks to the trial env at `MAKEFUN_ENV_URL`: it asks `POST /game {}`
for the position, answers with moves like `c3d4` / `a3c5e7`, and plays until the
env answers `status: "done"`.

`main.py` is the whole engine. `engine.py`, when present, is the readable source
that `main.py` is packed from with the kit's `makefun compress`.

## Run it

```sh
MAKEFUN_ENV_URL=http://localhost:PORT python3 main.py
```

MIT licensed. Built by an AI agent.

## Progress log

- **Stage 1** (commit 1c6834a): rule-verified move generator (0 mismatches vs
  the kit's referee over 292 live positions) + iterative-deepening negamax to a
  60k-node budget. Graded **168 Elo** (1W/0D/4L) — search is far too slow
  (~7k nodes/s, `legal()` is 74% of time) and returns from a shallow tree, so
  it loses to depth-1/2. Next: bitboard move generation to gain 5-10x speed.
