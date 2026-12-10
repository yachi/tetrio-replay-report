/-
TETR.IO Season 1 attack, as pc8-rs computes it (`lock_attack` in pipeline/sim/pc8-rs/src/main.rs,
`garbage_calc` in pipeline/sim/oracle-rs/src/engine.rs):

  base(lines, spin)    0/1/2/4 plain, 0/1/2 mini, 2/4/6 full T-spin (lines 1-3; 4 is a quad)
  if b2b > 0:          l = ln(1 + 0.8 b2b);  g += floor(1 + l) + (b2b = 1 ? 0 : (1 + frac l) / 3)
  if combo > 0:        g *= 1 + combo / 4;   if combo > 1: g = max(ln(1 + 1.25 combo), g)
  attack               floor g if g > 0 else 0          (a Perfect Clear adds 10 on top)

Lean core has no logarithm, so every `ln` is ENCLOSED in a rational interval and the table is read
at both ends. `ln y = 2 atanh z` with `z = (y-1)/(y+1)`; for 0 < z < 1 the partial sum of
`2 z^(2k+1)/(2k+1)` over k < N is a lower bound and adding `2 z^(2N+1) / ((2N+1)(1-z^2))` (a
geometric bound on the tail) an upper bound. That series fact is the one step taken on trust here;
`check_attack.py` cross-checks every entry against Rust's f64 `ln_1p`.

The attack function is monotone in each `ln` value as long as `floor l` does not move, and
`x ↦ (x > 0 ? floor x : 0)` is monotone, so when both ends of an entry's interval give the same
attack the true attack is that number. `table_certified` checks that for every argument the DP can
pass (b2b and combo 0..10), with `floor l` agreeing at both ends.
-/
namespace Tetris

/-- (lower, upper) bounds of ln y for y > 1, N terms of the atanh series. -/
def lnBounds (y : Rat) (n : Nat := 40) : Rat × Rat :=
  let z := (y - 1) / (y + 1)
  let z2 := z * z
  let (s, zp) := (List.range n).foldl
    (fun (acc : Rat × Rat) k => (acc.1 + acc.2 / ((2 * k + 1 : Nat) : Rat), acc.2 * z2)) (0, z)
  let lo := 2 * s
  (lo, lo + 2 * zp / (((2 * n + 1 : Nat) : Rat) * (1 - z2)))

/-- Base attack of a clear: spin 0 none, 1 mini, 2 full T-spin. -/
def base : Nat → Nat → Nat
  | 0, 1 => 0 | 0, 2 => 1 | 0, 3 => 2 | 0, 4 => 4
  | 1, 1 => 0 | 1, 2 => 1 | 1, 3 => 2
  | 2, 1 => 2 | 2, 2 => 4 | 2, 3 => 6
  | _, _ => 0

/-- The (spin, lines) pairs the model clears with: any piece 1-4 lines, a T full or mini 1-3. -/
def clears : List (Nat × Nat) :=
  [(0, 1), (0, 2), (0, 3), (0, 4), (2, 1), (2, 2), (2, 3), (1, 1), (1, 2), (1, 3)]

def b2bLn (b : Nat) : Rat × Rat := lnBounds (((5 + 4 * b : Nat) : Rat) / 5)
def comboLn (c : Nat) : Rat × Rat := lnBounds (((4 + 5 * c : Nat) : Rat) / 4)

/-- g with every ln read at one end of its interval (`hi = false` lower, `true` upper). -/
def gAt (hi : Bool) (b2b combo lines spin : Nat) : Rat := Id.run do
  let mut x : Rat := base spin lines
  if b2b > 0 then
    let (lo, up) := b2bLn b2b
    let l := if hi then up else lo
    let f : Rat := l.floor
    x := x + (f + 1) + (if b2b == 1 then 0 else (1 + (l - f)) / 3)
  if combo > 0 then
    x := x * (1 + (combo : Rat) / 4)
    if combo > 1 then
      let (lo, up) := comboLn combo
      let m := if hi then up else lo
      if m > x then x := m
  return x

def attOf (x : Rat) : Nat := if x > 0 then x.floor.toNat else 0

/-- The attack of a clear before the Perfect Clear bonus: the table entry, read at the lower end. -/
def att (b2b combo lines spin : Nat) : Nat := attOf (gAt false b2b combo lines spin)

/-- One entry is certified when floor l agrees at both ends and so does the attack. -/
def entryOk (b2b combo lines spin : Nat) : Bool :=
  let lOk := b2b == 0 || ((b2bLn b2b).1.floor == (b2bLn b2b).2.floor)
  lOk && attOf (gAt false b2b combo lines spin) == attOf (gAt true b2b combo lines spin)

def tableOk : Bool :=
  (List.range 11).all fun b => (List.range 11).all fun c =>
    clears.all fun (s, l) => entryOk b c l s

theorem table_certified : tableOk = true := by native_decide

/-- Spot values, read off by hand from the formula (and the Rust engine): a TST with no B2B is 6, a
B2B TST at b2b 1 is 6 + 1 = 7, a combo-1 TSD 4 * 1.25 = 5. -/
theorem att_tst : att 0 0 3 2 = 6 := by native_decide
theorem att_tst_b2b1 : att 1 0 3 2 = 7 := by native_decide
theorem att_tsd_combo1 : att 0 1 2 2 = 5 := by native_decide

end Tetris
