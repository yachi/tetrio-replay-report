import Tetris.Attack
/-
An upper bound on the attack of ANY 8-line Perfect Clear opener under the Season 1 table.

The model drops the board's geometry and keeps only what bounds the attack:

* 20 pieces are placed (80 cells = 8 lines); line clears total exactly 8, and the cells on the
  board, 4(p+1) - 10L, never go negative.
* The board is empty for the first time after the last piece: an earlier Perfect Clear is not
  counted (pc8-rs's `place_f` skips it), so a clear that empties the board before piece 20 is
  forbidden. `midPC = true` allows it, as a contrast.
* Any piece may clear 1-4 lines with no spin; only a T may spin, full or mini, clearing 1-3. That
  is a relaxation (a real board allows fewer of these), so the bound is an upper bound.
* The pieces come from a 7-bag: exactly one T in every 7 dealt. The deal is chosen by the
  maximiser too (the bound holds for every deal). One hold slot: place the current piece, or swap
  it with the held one, or (hold empty) hold it and place the next. `bag = false` drops the bag
  (any piece may be a T), as a contrast.
* Attack per clear as `Tetris.att` (B2B and combo as `lock_attack`), plus 10 at the Perfect Clear.

`solve bag midPC` is the exact maximum of that model by backward induction over
(piece count, T already dealt in this bag, hold contents, lines, b2b, combo).
-/
namespace Tetris

def NEG : Int := -1000000

/-- States of one layer: ts 2 × hold 3 (0 empty, 1 T, 2 other) × lines 0..8 × b2b -1..8 × combo -1..8. -/
def idx (ts : Bool) (h L : Nat) (b2b combo : Int) : Nat :=
  ((((if ts then 1 else 0) * 3 + h) * 9 + L) * 10 + (b2b + 1).toNat) * 10 + (combo + 1).toNat

def layerSize : Nat := 2 * 3 * 9 * 10 * 10

/-- The pieces dealt at index i (1 = T, 2 = other) with the "T already dealt this bag" flag after. -/
def deal (bag : Bool) (i : Nat) (ts : Bool) : List (Nat × Bool) :=
  if !bag then [(1, false), (2, false)] else
  let pos := i % 7
  let reset := fun (b : Bool) => if pos == 6 then false else b
  (if !ts then [(1, reset true)] else []) ++ (if ts || pos != 6 then [(2, reset ts)] else [])

/-- (piece placed, hold after, flag after) for every move from (p, ts, h). -/
def moves (bag : Bool) (p : Nat) (ts : Bool) (h : Nat) : List (Nat × Nat × Bool) :=
  let i := p + (if h == 0 then 0 else 1)
  (deal bag i ts).flatMap fun (x, t1) =>
    [(x, h, t1)] ++
    (if h != 0 then [(h, x, t1)] else (deal bag (i + 1) t1).map fun (z, t2) => (z, x, t2))

/-- `att` for b2b, combo 0..8 and every (spin, lines), computed once: the DP looks it up instead of
re-running the ln series millions of times. `attTab_eq` proves the lookup equals `att` everywhere
the DP reads it. -/
def attKey (b2b combo lines spin : Nat) : Nat := ((b2b * 9 + combo) * 5 + lines) * 3 + spin

def attTab : Array Nat := Id.run do
  let mut out := Array.replicate (9 * 9 * 5 * 3) 0
  for b in List.range 9 do
    for c in List.range 9 do
      for (s, l) in clears do
        out := out.set! (attKey b c l s) (att b c l s)
  return out

def attL (b2b combo lines spin : Nat) : Nat := attTab.getD (attKey b2b combo lines spin) 0

theorem attTab_eq : ((List.range 9).all fun b => (List.range 9).all fun c =>
    clears.all fun (s, l) => attL b c l s == att b c l s) = true := by native_decide

def get (V : Array Int) (ts : Bool) (h L : Nat) (b2b combo : Int) : Int :=
  if L ≤ 8 ∧ b2b ≤ 8 ∧ combo ≤ 8 then V.getD (idx ts h L b2b combo) NEG else NEG

/-- One layer of backward induction: the values after p pieces from those after p + 1. -/
def layer (bag midPC : Bool) (p : Nat) (next : Array Int) : Array Int := Id.run do
  let mut out := Array.replicate layerSize NEG
  for tsN in [0, 1] do
    let ts := tsN == 1
    for h in [0, 1, 2] do
      for L in List.range 9 do
        for bi in List.range 10 do
          for ci in List.range 10 do
            let b2b : Int := bi - 1
            let combo : Int := ci - 1
            let mut best := NEG
            for (k, h2, t) in moves bag p ts h do
              let cells : Int := 4 * (p + 1) - 10 * L
              if cells > 0 then
                best := max best (get next t h2 L b2b (-1))
              for (s, l) in clears do
                if s != 0 && k != 1 then continue
                let c2 := cells - 10 * l
                if c2 < 0 || L + l > 8 then continue
                if c2 == 0 && p + 1 < 20 && !midPC then continue
                let combo' := combo + 1
                let b2b' := if s > 0 || l ≥ 4 then b2b + 1 else -1
                -- attTab covers b2b, combo in 0..8; past that `get` is NEG anyway
                if combo' > 8 || b2b' > 8 then continue
                let a : Int := attL b2b'.toNat combo'.toNat l s + (if c2 == 0 then 10 else 0)
                let v := get next t h2 (L + l) b2b' combo'
                if v > NEG then best := max best (a + v)
            out := out.set! (idx ts h L b2b combo) best
  return out

def final : Array Int := Id.run do
  let mut out := Array.replicate layerSize NEG
  for tsN in [0, 1] do
    for h in [0, 1, 2] do
      for bi in List.range 10 do
        for ci in List.range 10 do
          out := out.set! (idx (tsN == 1) h 8 (bi - 1) (ci - 1)) 0
  return out

def solve (bag midPC : Bool) : Int :=
  let V0 := (List.range 20).reverse.foldl (fun V p => layer bag midPC p V) final
  get V0 false 0 0 (-1) (-1)

/-- The theorem: no 8-line Perfect Clear opener can make more than 32 attack. -/
theorem bound_32 : solve true false = 32 := by native_decide

/-- Contrasts: an earlier Perfect Clear allowed, and the 7-bag dropped. They show which
assumption does the work; neither is the game pc8-rs searches. -/
theorem midPC_55 : solve true true = 55 := by native_decide
theorem noBag_68 : solve false false = 68 := by native_decide
theorem noBag_midPC_71 : solve false true = 71 := by native_decide

end Tetris
