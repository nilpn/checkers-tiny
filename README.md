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

- **Stage 2** (bitboard rewrite): move generation on four 32-bit masks,
  validated against the referee (0 mismatches on 700+ positions, plus 235
  applied moves). ~28k nodes/s, ~4x faster. Graded **967 Elo** (4W/16D/4L),
  packed main.py 2563 bytes.
- Measured, not assumed: a capture-quiescence extension **lowered** strength at
  equal nodes (0W/6D/6L vs 1W/8D/3L vs depth-6) because checkers already forces
  captures and it starved main-search depth. Disabled.
- Node budget sized from real timing: ~6-12k nodes/move keeps a 24-game trial
  near 100-150 s of the 360 s clock, leaving headroom for grader load.

- **Stage 3** (PVS + TT + killers/history + house PST eval): reaches depth 8 in
  4.5k nodes (was 6). The eval was the real bottleneck — matching the house's
  piece-square eval flipped v3 vs depth-6 from 0W/8D/8L to 6W/6D/4L. Best
  trial **1137 Elo** (12k nodes, 4W/18D/2L), packed 2968 bytes.
- **Determinism / clock**: the trial's 360 s clock counts wall time on our
  moves. At 16k nodes a trial used 97% (>360 s with one slow game) and the
  grade went nondeterministic (unranked). 12k nodes uses ~44% (max move
  0.4 s), the safe sweet spot. Always grade solo: concurrent CPU load caused a
  false nondeterministic result.

- **Stage 4** (eval tuning round): tried trade-term divisor 64/96/160,
  removing the trade term, and king values 150/200; also aspiration windows.
  The divisor 64 won more head-to-heads vs depth-4 (21W/8D/1L vs 15W/14D/1L
  over 30 games) but scored **no better on the real ladder** (1005-1009), since
  the real schedule sends us to depth-6 and the odds levels. King value and
  aspiration made no difference. Kept the house eval at **8k nodes**
  (1049 / 1093 Elo, 68% / 32% of the clock, always valid).
