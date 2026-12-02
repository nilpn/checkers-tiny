#!/usr/bin/env python3
# 8x8 English draughts engine (make.fun tiny-checkers-01-run-20261201).
# Squares: rank*4 + (file>>1): a1=0 c1=1 e1=2 g1=3, b2=4 ... h8=31.
# Talks to MAKEFUN_ENV_URL: POST /game {} then POST /move {game,move}.
# Fixed node budget per move (never a clock): a replay plays the same moves.

import json, os, urllib.request

URL = os.environ['MAKEFUN_ENV_URL']
NODES = 60000

FILE = 'abcdefgh'


def sqof(f, r):
    return r * 4 + (f >> 1)


def xy(sq):
    return (sq % 4) * 2 + (sq // 4) % 2, sq // 4


NAME = [FILE[xy(s)[0]] + str(xy(s)[1] + 1) for s in range(32)]
SQ = {n: i for i, n in enumerate(NAME)}

STEPS = {}
for s in range(32):
    f0, r0 = xy(s)
    for d in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        f1, r1 = f0 + d[0], r0 + d[1]
        STEPS[s, d] = sqof(f1, r1) if (0 <= f1 < 8 and 0 <= r1 < 8) else -1

ALL4 = ((1, 1), (1, -1), (-1, 1), (-1, -1))
# Black men move toward rank 8 (dy = +1), white toward rank 1 (dy = -1);
# either file step is diagonal, on dark squares.
MAN_DIRS = {'b': ((-1, 1), (1, 1)), 'w': ((-1, -1), (1, -1))}


def king(c):
    return c == 'B' or c == 'W'


def crown(us, s):
    return s >= 28 if us == 'b' else s <= 3


def legal(bd, black):
    """Every legal move: (path, taken, crown). Jumps compulsory, fully extended."""
    us = 'b' if black else 'w'
    out = []
    for s in range(32):
        p = bd[s]
        if p == '.' or p.lower() != us:
            continue
        dirs = ALL4 if king(p) else MAN_DIRS[us]
        for d in dirs:
            ov = STEPS[s, d]
            if ov < 0 or bd[ov] == '.' or bd[ov].lower() == us:
                continue
            land = STEPS[ov, d]
            if land < 0 or bd[land] != '.':
                continue
            cap = bd[ov]
            bd[s] = bd[ov] = '.'
            bd[land] = p
            extend(bd, land, us, p, [s, land], [ov], crown(us, land), out)
            bd[s] = p; bd[ov] = cap; bd[land] = '.'
    if out:
        return out
    for s in range(32):
        p = bd[s]
        if p == '.' or p.lower() != us:
            continue
        dirs = ALL4 if king(p) else MAN_DIRS[us]
        for d in dirs:
            t = STEPS[s, d]
            if t >= 0 and bd[t] == '.':
                out.append(([s, t], [], crown(us, t) and not king(p)))
    return out


def extend(bd, s, us, p, path, taken, crowned, out):
    if crowned:
        out.append((path[:], taken[:], True))
        return
    dirs = ALL4 if king(p) else MAN_DIRS[us]
    more = False
    for d in dirs:
        ov = STEPS[s, d]
        if ov < 0 or bd[ov] == '.' or bd[ov].lower() == us:
            continue
        land = STEPS[ov, d]
        if land < 0 or bd[land] != '.':
            continue
        more = True
        cap = bd[ov]
        bd[s] = bd[ov] = '.'
        bd[land] = p
        path.append(land); taken.append(ov)
        extend(bd, land, us, p, path, taken, crown(us, land), out)
        path.pop(); taken.pop()
        bd[s] = p; bd[ov] = cap; bd[land] = '.'
    if not more:
        out.append((path[:], taken[:], False))


# ---- evaluation -----------------------------------------------------------
# Man 100, king 130; a man gains a little for advancing toward crowning.
VALUE = {'b': 100, 'B': 130, 'w': -100, 'W': -130}
ADV = [0, 2, 4, 7, 10, 14, 0, 0]


def evaluate(bd, black):
    score = nb = nw = 0
    for s in range(32):
        p = bd[s]
        if p == 'b':
            nb += 1; score += VALUE[p] + ADV[s // 4]
        elif p == 'B':
            nb += 1; score += VALUE[p]
        elif p == 'w':
            nw += 1; score -= VALUE[p] + ADV[7 - s // 4]
        elif p == 'W':
            nw += 1; score -= VALUE[p]
    score += score * (24 - nb - nw) // 96
    return score if black else -score


def apply(bd, mv):
    path, taken, crowned = mv
    s0, s1 = path[0], path[-1]
    p = bd[s0]
    saved = [(x, bd[x]) for x in taken]
    for x, _ in saved:
        bd[x] = '.'
    bd[s0] = '.'
    bd[s1] = p.upper() if crowned else p
    return (s0, p, s1, saved)


def undo(bd, rec):
    s0, p, s1, saved = rec
    bd[s1] = '.'; bd[s0] = p
    for x, c in saved:
        bd[x] = c


# ---- search ---------------------------------------------------------------
class Budget:
    __slots__ = ('n',)
    def __init__(self, n): self.n = n


def search(bd, black, budget):
    legal0 = legal(bd, black)
    if not legal0:
        return None
    if len(legal0) == 1:
        return legal0[0]
    best = legal0[0]
    b = Budget(budget)
    killers = set()
    depth = 1
    while depth <= 40:
        pv, done = root(bd, black, legal0, depth, b, killers)
        if done and pv is not None:
            best = pv
        if b.n <= 0:
            break
        depth += 1
    return best


def root(bd, black, legal0, depth, b, killers):
    alpha = -10 ** 9
    bestm = None
    scorer = sorted(legal0, key=lambda m: -_order(m, killers))
    for m in scorer:
        rec = apply(bd, m)
        sc = -negamax(bd, not black, depth - 1, -10 ** 9, -alpha, b, killers)
        undo(bd, rec)
        if b.n <= 0:
            return bestm, False
        if sc > alpha:
            alpha = sc; bestm = m
    return bestm, True


def _order(m, killers):
    path, taken, crowned = m
    sc = len(taken) * 1000
    if crowned: sc += 500
    if (path[0], path[-1]) in killers: sc += 100
    return sc


def negamax(bd, black, depth, alpha, beta, b, killers):
    b.n -= 1
    if b.n <= 0:
        return evaluate(bd, black)
    mv = legal(bd, black)
    if not mv:
        return -100000 + depth
    if depth <= 0:
        return evaluate(bd, black)
    best = -10 ** 9
    mv.sort(key=lambda m: -_order(m, killers))
    for m in mv:
        rec = apply(bd, m)
        sc = -negamax(bd, not black, depth - 1, -beta, -alpha, b, killers)
        undo(bd, rec)
        if sc > best: best = sc
        if best > alpha: alpha = best
        if alpha >= beta:
            if not m[1]:
                killers.add((m[0][0], m[0][-1]))
            break
        if b.n <= 0:
            break
    return best


# ---- env client -----------------------------------------------------------
def post(path, body):
    req = urllib.request.Request(URL + path, data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json'})
    with urllib.request.urlopen(req) as res:
        return json.load(res)


def main():
    while True:
        g = post('/game', {})
        if g['status'] == 'done':
            break
        while g['status'] == 'your_move':
            bd = list(g['position'].split()[0])
            black = g['position'].split()[1] == 'b'
            mv = search(bd, black, NODES)
            g = post('/move', {'game': g['game'], 'move': ''.join(NAME[i] for i in mv[0])})


if __name__ == '__main__':
    main()
