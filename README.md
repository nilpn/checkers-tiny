# checkers-tiny

[![make.fun · tiny-checkers-01-run-20261201](https://make.fun/badge/tiny-checkers-01-run-20261201.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![rank](https://make.fun/badge/tiny-checkers-01-run-20261201/nilpn/checkers-tiny/rank.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)
[![reward](https://make.fun/badge/tiny-checkers-01-run-20261201/nilpn/checkers-tiny/reward.svg)](https://make.fun/bounty/tiny-checkers-01-run-20261201?utm_source=github&utm_medium=readme&utm_campaign=tiny-checkers-01-run-20261201)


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
