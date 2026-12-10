#!/usr/bin/env python3
"""Cross-check Tetris/Attack.lean's certified table against f64, as the Rust engine computes it.

Recomputes garbage_calc (pipeline/sim/oracle-rs/src/engine.rs) with math.log1p, which is the same
libm log1p the Rust f64::ln_1p calls, for every argument Attack.lean certifies (b2b and combo 0..10,
every clear in the model), and with exact rationals for the ln enclosure Lean uses. Prints the
smallest distance of any f64 value from an integer (how close a table entry is to flipping) and
fails if the f64 attack differs from the rational-interval one anywhere.
"""
import math
from fractions import Fraction as F

BASE = {(0,1):0,(0,2):1,(0,3):2,(0,4):4,(1,1):0,(1,2):1,(1,3):2,(2,1):2,(2,2):4,(2,3):6}

def g64(b2b, combo, lines, spin):
    x = float(BASE[(spin, lines)])
    if b2b > 0:
        l = math.log1p(b2b * 0.8)
        x += math.floor(1 + l) + (0 if b2b == 1 else (1 + l % 1) / 3)
    if combo > 0:
        x *= 1 + 0.25 * combo
        if combo > 1:
            x = max(math.log1p(combo * 1.25), x)
    return x

def ln_bounds(y, n=40):
    z = (y - 1) / (y + 1); z2 = z * z; s = F(0); zp = z
    for k in range(n):
        s += zp / (2 * k + 1); zp *= z2
    lo = 2 * s
    return lo, lo + 2 * zp / ((2 * n + 1) * (1 - z2))

def g_at(hi, b2b, combo, lines, spin):
    x = F(BASE[(spin, lines)])
    if b2b > 0:
        lo, up = ln_bounds(F(5 + 4 * b2b, 5)); l = up if hi else lo; f = math.floor(l)
        x += f + 1 + (0 if b2b == 1 else (1 + (l - f)) / 3)
    if combo > 0:
        x *= 1 + F(combo, 4)
        if combo > 1:
            lo, up = ln_bounds(F(4 + 5 * combo, 4)); m = up if hi else lo
            x = max(m, x)
    return x

att = lambda x: math.floor(x) if x > 0 else 0
worst = (9, None); bad = 0; n = 0
for b in range(11):
    for c in range(11):
        for (s, l) in BASE:
            n += 1
            x = g64(b, c, l, s)
            lo, hi = g_at(False, b, c, l, s), g_at(True, b, c, l, s)
            if not (att(lo) == att(hi) == att(x)):
                bad += 1; print("MISMATCH", b, c, l, s, x, float(lo), float(hi))
            d = abs(x - round(x))
            if 1e-12 < d < worst[0]: worst = (d, (b, c, l, s, x))
print(f"{n} entries, {bad} mismatches; nearest non-integer value to an integer: {worst}")
raise SystemExit(1 if bad else 0)
