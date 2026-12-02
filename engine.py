#!/usr/bin/env python3
import json
# Bitboard 8x8 English draughts engine (make.fun tiny-checkers-01-run-20261201).

FILE = 'abcdefgh'

NEIGH = [[-1, -1, -1, -1] for _ in range(32)]
for s in range(32):
    f = (s % 4) * 2 + (s // 4) % 2
    r = s // 4
    for i, (df, dr) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        f2, r2 = f + df, r + dr
        if 0 <= f2 < 8 and 0 <= r2 < 8:
            NEIGH[s][i] = r2 * 4 + (f2 >> 1)

STEP = [[-1] * 4 for _ in range(32)]
JUMP = [[-1] * 4 for _ in range(32)]
for s in range(32):
    for i in range(4):
        t = NEIGH[s][i]
        if t >= 0:
            STEP[s][i] = t
            JUMP[s][i] = NEIGH[t][i]

NAMES = [FILE[(s % 4) * 2 + (s // 4) % 2] + str(s // 4 + 1) for s in range(32)]
SQ = {n: i for i, n in enumerate(NAMES)}
CROWN = {'b': 0xF0000000, 'w': 0xF}
MAN_DIRS = {'b': (0, 1), 'w': (2, 3)}
ALL4 = (0, 1, 2, 3)


def bits(m):
    while m:
        b = m & -m
        yield b.bit_length() - 1
        m ^= b


def board_from(pos):
    bm = bk = wm = wk = 0
    for s, c in enumerate(pos):
        b = 1 << s
        if c == 'b': bm |= b
        elif c == 'B': bk |= b
        elif c == 'w': wm |= b
        elif c == 'W': wk |= b
    return bm, bk, wm, wk


def legal(bd, black):
    """(from, to, captured_mask, crown) for every legal move; jumps compulsory.

    The board is read as a set of occupied squares, with the moving piece
    lifted during its jump chain; captured men leave `occ` as the chain goes."""
    bm, bk, wm, wk = bd
    us = bm | bk if black else wm | wk
    kingdom = bk if black else wk
    them = wm | wk if black else bm | bk
    occ = bm | bk | wm | wk
    fwd = MAN_DIRS['b' if black else 'w']
    crownmask = CROWN['b' if black else 'w']
    out = []
    for s in bits(us):
        isk = (kingdom >> s) & 1
        dirs = ALL4 if isk else fwd
        for i in dirs:
            t = STEP[s][i]
            if t < 0 or not (them >> t) & 1:
                continue
            ld = JUMP[s][i]
            if ld < 0 or ((occ ^ (1 << s)) >> ld) & 1:
                continue
            _jumps(s, s, isk, black, fwd, crownmask,
                   occ ^ (1 << s), them, [s], 0, out)
            break
    if out:
        return out
    for s in bits(us):
        isk = (kingdom >> s) & 1
        dirs = ALL4 if isk else fwd
        for i in dirs:
            t = STEP[s][i]
            if t >= 0 and not (occ >> t) & 1:
                out.append((s, [s, t], 0, (not isk) and bool((1 << t) & crownmask)))
    return out


def _jumps(origin, s, isk, black, fwd, crownmask, occ, them, path, cap, out):
    dirs = ALL4 if isk else fwd
    more = False
    for i in dirs:
        t = STEP[s][i]
        if t < 0 or not (them >> t) & 1 or (cap >> t) & 1:
            continue
        ld = JUMP[s][i]
        if ld < 0 or (occ >> ld) & 1:
            continue
        more = True
        crowned = (not isk) and bool((1 << ld) & crownmask)
        path.append(ld)
        nocc = occ & ~(1 << t) & ~(1 << s) | (1 << ld)
        if crowned:
            out.append((origin, list(path), cap | (1 << t), True))
        else:
            _jumps(origin, ld, isk, black, fwd, crownmask, nocc, them,
                   path, cap | (1 << t), out)
        path.pop()
    if not more and len(path) > 1:
        out.append((origin, list(path), cap, False))


# ---- eval / apply / search (bitboard) -------------------------------------
VALUE_BM, VALUE_BK = 100, 130
ADV = [0, 2, 4, 7, 10, 14, 0, 0]


def evaluate(bd, black):
    bm, bk, wm, wk = bd
    score = 0
    for s in bits(bm):
        score += VALUE_BM + ADV[s // 4]
    score += bin(bk).count('1') * VALUE_BK
    for s in bits(wm):
        score -= VALUE_BM + ADV[7 - s // 4]
    score -= bin(wk).count('1') * VALUE_BK
    n = bin(bm | bk | wm | wk).count('1')
    score += score * (24 - n) // 96
    return score if black else -score


def apply(bd, mv, black):
    bm, bk, wm, wk = bd
    f, path, cap, crowned = mv
    t = path[-1]
    bf = 1 << f
    if black:
        if bk & bf:
            bk = (bk & ~bf) | (1 << t)
        else:
            bm &= ~bf
            if crowned:
                bk |= 1 << t
            else:
                bm |= 1 << t
        wm &= ~cap; wk &= ~cap
    else:
        if wk & bf:
            wk = (wk & ~bf) | (1 << t)
        else:
            wm &= ~bf
            if crowned:
                wk |= 1 << t
            else:
                wm |= 1 << t
        bm &= ~cap; bk &= ~cap
    return (bm, bk, wm, wk)


class B:
    __slots__ = ('n',)
    def __init__(self, n): self.n = n


def search(bd, black, budget):
    l0 = legal(bd, black)
    if not l0:
        return None
    if len(l0) == 1:
        return l0[0]
    best = l0[0]
    b = B(budget)
    depth = 1
    while depth <= 40:
        pv, done = root(bd, black, l0, depth, b)
        if done and pv is not None:
            best = pv
        if b.n <= 0:
            break
        depth += 1
    return best


def _o(mv):
    return len(mv[1]) - 1  # captures count (path entries minus start approx)


def order(mv):
    f, path, cap, crowned = mv
    return (bin(cap).count('1')) * 1000 + (500 if crowned else 0)


def root(bd, black, l0, depth, b):
    alpha = -10 ** 9
    bestm = None
    for m in sorted(l0, key=order, reverse=True):
        nb = apply(bd, m, black)
        sc = -neg(bd, nb, not black, depth - 1, -10 ** 9, -alpha, b)
        if b.n <= 0:
            return bestm, False
        if sc > alpha:
            alpha = sc; bestm = m
    return bestm, True


def neg(bd, nb, black, depth, alpha, beta, b, ext=0):
    b.n -= 1
    if b.n <= 0:
        return evaluate(nb, black)
    mv = legal(nb, black)
    if not mv:
        return -100000 + depth
    if depth <= 0:
        # quiescence: at the horizon, if a capture is forced, keep going a bit
        if False and ext < 6:
            best = -10 ** 9
            for m in sorted(mv, key=order, reverse=True):
                c = apply(nb, m, black)
                sc = -neg(nb, c, not black, 0, -beta, -alpha, b, ext + 1)
                if sc > best: best = sc
                if best > alpha: alpha = best
                if alpha >= beta: break
                if b.n <= 0: break
            return best
        return evaluate(nb, black)
    best = -10 ** 9
    for m in sorted(mv, key=order, reverse=True):
        c = apply(nb, m, black)
        sc = -neg(nb, c, not black, depth - 1, -beta, -alpha, b)
        if sc > best: best = sc
        if best > alpha: alpha = best
        if alpha >= beta: break
        if b.n <= 0: break
    return best


# ---- env client -----------------------------------------------------------
NODES = 12000
import os, urllib.request
URL = os.environ.get('MAKEFUN_ENV_URL', '')


def post(path, body):
    r = urllib.request.Request(URL + path, data=json.dumps(body).encode(),
                               headers={'content-type': 'application/json'})
    return json.load(urllib.request.urlopen(r))


def main():
    while True:
        g = post('/game', {})
        if g['status'] == 'done':
            break
        while g['status'] == 'your_move':
            pos = g['position'].split()[0]
            black = g['position'].split()[1] == 'b'
            mv = search(board_from(pos), black, NODES)
            g = post('/move', {'game': g['game'], 'move': ''.join(NAMES[x] for x in mv[1])})


if __name__ == '__main__':
    main()
