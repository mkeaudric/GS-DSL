import Std
/-! Timed register graphs. Structure fields are total functions of the level
and the pre-update environment. Counts use Nat. Only valid programs whose
evaluated weights are nonnegative are represented. -/
namespace Timed
abbrev Regs := List Int
abbrev Eval (α : Type) := Nat → Regs → α
structure Token where
  state : Nat
  regs : Regs
  copies : Nat
  deriving Repr, DecidableEq
structure Event where
  wait : Nat
  tok : Token
  deriving Repr, DecidableEq
structure Rule where
  src : Nat
  dst : Nat
  lag : Nat -- actual delay = lag + 1
  bounds : Option (Eval Int × Eval Int)
  guard : Eval Int
  weight : Eval Nat
  update : Eval Regs
structure Program where
  seeds : List Token
  rules : List Rule
  observe : Nat → Eval Int

def environments (r : Rule) (t : Nat) (x : Regs) : List Regs :=
  match r.bounds with
  | none => [x]
  | some (lo,hi) =>
    let l := lo t x
    (List.range ((hi t x - l).toNat)).map (fun (j : Nat) => x ++ [l + (j : Int)])

def fire (r : Rule) (t : Nat) (b : Token) (x : Regs) : List Event :=
  if r.guard t x = 0 ∨ b.copies * r.weight t x = 0 then []
  else [⟨r.lag, r.dst, r.update t x, b.copies * r.weight t x⟩]

def spawn (p : Program) (t : Nat) (b : Token) : List Event :=
  p.rules.flatMap fun r =>
    if r.src = b.state then (environments r t b.regs).flatMap (fire r t b)
    else []

theorem enabled (p : Program) (t : Nat) (b : Token) (e : Event) :
    e ∈ spawn p t b ↔ ∃ r ∈ p.rules, r.src = b.state ∧
      ∃ x ∈ environments r t b.regs, r.guard t x ≠ 0 ∧
      b.copies * r.weight t x ≠ 0 ∧
      e = ⟨r.lag, r.dst, r.update t x, b.copies * r.weight t x⟩ := by
  simp only [spawn, List.mem_flatMap]
  apply exists_congr
  intro r
  by_cases hs : r.src = b.state
  · simp only [hs, if_true, true_and, List.mem_flatMap]
    apply and_congr_right
    intro _
    apply exists_congr
    intro x
    by_cases hg : r.guard t x = 0 <;>
      by_cases hw : b.copies * r.weight t x = 0 <;> simp [fire,hg,hw]
  · simp [hs]

def contribution (p : Program) (t : Nat) (b : Token) : Int :=
  (b.copies : Int) * p.observe b.state t b.regs

def initial (p : Program) := p.seeds.map (fun b => Event.mk 0 b)

def advance (p : Program) (t : Nat) : Event → List Event
  | ⟨0,b⟩ => spawn p t b
  | ⟨j+1,b⟩ => [⟨j,b⟩]

def readNow (p : Program) (t : Nat) : Event → Int
  | ⟨0,b⟩ => contribution p t b
  | ⟨_+1,_⟩ => 0

def tick (p : Program) (t : Nat) (q : List Event) :=
  q.flatMap (advance p t)

def execute (p : Program) (t : Nat) (q : List Event) : Nat → List Int
  | 0 => []
  | h+1 => (q.map (readNow p t)).sum :: execute p (t+1) (tick p t q) h

-- The denotation unfolds a single pending event along its descendant paths.
-- It never maintains or advances a global queue.
def path (p : Program) (t : Nat) : Nat → Event → Int
  | 0, ⟨0,b⟩ => contribution p t b
  | 0, ⟨_+1,_⟩ => 0
  | h+1, ⟨j+1,b⟩ => path p (t+1) h ⟨j,b⟩
  | h+1, ⟨0,b⟩ => ((spawn p t b).map (path p (t+1) h)).sum

theorem silence (p : Program) (b : Token) (t h j : Nat) (lt : h < j) :
    path p t h ⟨j,b⟩ = 0 := by
  induction h generalizing t j with
  | zero => cases j with
    | zero => omega
    | succ => rfl
  | succ h ih =>
    cases j with
    | zero => omega
    | succ j => exact ih (t+1) j (by omega)

theorem arrival (p : Program) (b : Token) (t j h : Nat) :
    path p t (j+h) ⟨j,b⟩ = path p (t+j) h ⟨0,b⟩ := by
  induction j generalizing t with
  | zero => simp
  | succ j ih =>
    rw [Nat.succ_add, path, ih, show t+1+j=t+j.succ by omega]

theorem due (p : Program) (b : Token) (t j : Nat) :
    path p (t+1) j ⟨j,b⟩ = contribution p (t+(j+1)) b := by
  have h := arrival p b (t+1) j 0
  rw [show t+1+j=t+(j+1) by omega] at h
  exact h

def value (p : Program) (t : Nat) (q : List Event) (h : Nat) :=
  (q.map (path p t h)).sum

theorem sum_cat (xs ys : List Int) : (xs ++ ys).sum = xs.sum + ys.sum := by
  induction xs with
  | nil => simp
  | cons a xs ih => simp [ih, Int.add_assoc]

theorem step_value (p : Program) (t : Nat) (q : List Event) (h : Nat) :
    value p t q (h+1) = value p (t+1) (tick p t q) h := by
  induction q with
  | nil => rfl
  | cons a q ih =>
    obtain ⟨j,b⟩ := a
    unfold value tick at *
    cases j <;> simp only [List.flatMap_cons, List.map_cons, List.sum_cons,
      advance, path, List.map_append, sum_cat, List.map_nil, List.sum_nil,
      Int.add_zero, ih]

def block (f : Nat → Int) (s : Nat) : Nat → List Int
  | 0 => []
  | h+1 => f s :: block f (s+1) h

theorem block_shift (f g : Nat → Int) (s h : Nat)
    (hx : ∀ i, f (s+i) = g i) : block f s h = block g 0 h := by
  have gen (j k : Nat) (e : ∀ i, f (j+i) = g (k+i)) : block f j h = block g k h := by
    induction h generalizing j k with
    | zero => rfl
    | succ h ih =>
      rw [block, block, show f j = g k from e 0, ih (j+1) (k+1)]
      intro i
      simpa [Nat.add_assoc] using e (1+i)
  apply gen s 0
  simpa using hx

theorem semantics (p : Program) (t : Nat) (q : List Event) (h : Nat) :
    execute p t q h = block (value p t q) 0 h := by
  induction h generalizing t q with
  | zero => rfl
  | succ h ih =>
    rw [execute, block, ih]
    have eq : readNow p t = path p t 0 := by
      funext a
      obtain ⟨j,b⟩ := a
      cases j <;> rfl
    rw [eq]
    congr 1
    symm
    exact block_shift (value p t q) (value p (t+1) (tick p t q)) 1 h (fun i => by rw [Nat.add_comm 1 i, step_value])

def trace (p : Program) := execute p 0 (initial p)
def series (p : Program) := value p 0 (initial p)

theorem trace_eq (p : Program) (h : Nat) :
    trace p h = block (series p) 0 h := semantics p 0 (initial p) h

theorem split_block (f : Nat → Int) (s m h : Nat) :
    block f s (m+h) = block f s m ++ block f (s+m) h := by
  induction m generalizing s with
  | zero => simp [block]
  | succ m ih =>
    rw [Nat.succ_add, block, block, ih, List.cons_append,
      show s+1+m=s+m.succ by omega]

theorem extend_trace (p : Program) (m h : Nat) :
    trace p (m+h) = trace p m ++ block (series p) m h := by
  simp only [trace_eq, split_block, Nat.zero_add]
#print axioms Timed.enabled
#print axioms Timed.due
#print axioms Timed.trace_eq
#print axioms Timed.extend_trace
end Timed
