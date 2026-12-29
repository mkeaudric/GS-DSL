import Std

/- GS-DSL, finite unit-delay fragment. Only the first k entries of a row
   and the declared rectangle of a matrix participate in observations. -/
namespace GS
abbrev Row := Nat → Int
abbrev Mat := Nat → Row

def total (is : List Nat) (f : Row) : Int :=
  (is.map f).sum

theorem total_congr {is : List Nat} {f g : Row}
    (h : ∀ i ∈ is, f i = g i) : total is f = total is g := by
  unfold total
  rw [List.map_congr_left h]

theorem total_add (is : List Nat) (f g : Row) :
    total is (fun i => f i + g i) = total is f + total is g := by
  induction is with
  | nil => simp [total]
  | cons i is ih =>
    simp only [total, List.map_cons, List.sum_cons] at *
    rw [ih]
    omega

theorem total_mul (is : List Nat) (f : Row) (b : Int) :
    total is f * b = total is (fun i => f i * b) := by
  induction is with
  | nil => simp [total]
  | cons i is ih =>
    simp only [total, List.map_cons, List.sum_cons] at *
    rw [Int.add_mul, ih]

theorem mul_total (is : List Nat) (a : Int) (f : Row) :
    a * total is f = total is (fun i => a * f i) := by
  rw [Int.mul_comm, total_mul]
  exact total_congr (fun _ _ => Int.mul_comm _ _)

theorem exchange (is js : List Nat) (f : Mat) :
    total is (fun i => total js (f i)) =
    total js (fun j => total is (fun i => f i j)) := by
  induction is with
  | nil =>
    have hz : ∀ l : List Nat, total l (fun _ => 0) = 0 := by
      intro l
      induction l with
      | nil => rfl
      | cons i l ih => simp [total] at *; exact ih
    exact (hz js).symm
  | cons i is ih =>
    change total js (f i) + total is (fun s => total js (f s)) =
      total js (fun j => f i j + total is (fun s => f s j))
    rw [ih, total_add]

def step (k : Nat) (v : Row) (B : Mat) : Row :=
  fun j => total (List.range k) (fun i => v i * B i j)

def dot (k : Nat) (v w : Row) : Int :=
  total (List.range k) (fun i => v i * w i)

def run (k : Nat) (B : Mat) (u : Row) : Nat → Row
  | 0 => u
  | n+1 => step k (run k B u n) B

def output (k : Nat) (B : Mat) (u w : Row) (n : Nat) : Int :=
  dot k (run k B u n) w

theorem assoc (k m : Nat) (v : Row) (B D : Mat) (j : Nat) :
    step m (step k v B) D j =
    total (List.range k) (fun i => v i * step m (B i) D j) := by
  unfold step
  simp only [total_mul, mul_total, Int.mul_assoc]
  exact exchange _ _ (fun b i => v i * (B i b * D b j))

structure Instance where
  k : Nat
  d : Nat
  u : Row
  x : Row
  w : Row
  B : Mat
  A : Mat
  D : Mat

def check (r : Instance) : Bool :=
  (List.range r.d).all (fun j => decide (step r.k r.u r.D j = r.x j)) &&
  (List.range r.k).all (fun i =>
    decide (r.w i = r.D i 0) &&
    (List.range r.d).all (fun j =>
      decide (step r.k (r.B i) r.D j = step r.d (r.D i) r.A j)))

theorem invariant (r : Instance) (h : check r = true) (n : Nat) :
    ∀ j < r.d, step r.k (run r.k r.B r.u n) r.D j = run r.d r.A r.x n j := by
  simp only [check, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq,
    List.mem_range] at h
  induction n with
  | zero => exact h.1
  | succ n ih =>
    intro j hj
    let v := run r.k r.B r.u n
    change step r.k (step r.k v r.B) r.D j =
      step r.d (run r.d r.A r.x n) r.A j
    rw [assoc]
    calc
      _ = total (List.range r.k) (fun i => v i * step r.d (r.D i) r.A j) := by
        apply total_congr
        intro i hi
        rw [(h.2 i (List.mem_range.mp hi)).2 j hj]
      _ = step r.d (step r.k v r.D) r.A j := (assoc _ _ _ _ _ _).symm
      _ = _ := by
        apply total_congr
        intro i hi
        exact congrArg (fun z => z * r.A i j) (ih i (List.mem_range.mp hi))

theorem sound (r : Instance) (hd : 0 < r.d) (h : check r = true) (n : Nat) :
    output r.k r.B r.u r.w n = run r.d r.A r.x n 0 := by
  have hi := invariant r h n 0 hd
  rw [← hi]
  simp only [check, Bool.and_eq_true, List.all_eq_true, decide_eq_true_eq] at h
  apply total_congr
  intro i hmem
  exact congrArg (fun z => run r.k r.B r.u n i * z) (h.2 i hmem).1

#print axioms GS.sound
end GS

namespace GS

def companion (d : Nat) (c : Row) : Mat :=
  fun i j => if j+1 < d then (if i == j+1 then 1 else 0) else c i

theorem pick (v : Row) (t n : Nat) :
    total (List.range n) (fun i => v i * (if i == t then 1 else 0)) =
      if t < n then v t else 0 := by
  induction n with
  | zero => simp [total]
  | succ n ih =>
    have snoc (f : Row) : total (List.range (n+1)) f =
        total (List.range n) f + f n := by
      have aux : ∀ l : List Int, (l ++ [f n]).sum = l.sum + f n := by
        intro l
        induction l with
        | nil => simp
        | cons a l e => simp [e, Int.add_assoc]
      simp [total, List.range_succ, aux]
    rw [snoc, ih]
    by_cases e : n = t
    · subst n
      simp
    · simp [e, show (t < n+1) = (t < n) from propext (by omega)]

theorem shift (d : Nat) (c x : Row) (j : Nat) (hj : j < d) (n : Nat) :
    run d (companion d c) x n j = run d (companion d c) x (n+j) 0 := by
  induction j generalizing n with
  | zero => rfl
  | succ j ih =>
    have hs : run d (companion d c) x (n+1) j =
        run d (companion d c) x n (j+1) := by
      simp only [run, step, companion, if_pos hj]
      rw [pick, if_pos hj]
    rw [← hs, ih (by omega), show n+1+j = n+(j+1) from by omega]

def realizes (d : Nat) (x c : Row) (a : Nat → Int) : Prop :=
  (∀ j < d, a j = x j) ∧
  (∀ n, a (n+d) = total (List.range d) (fun i => a (n+i) * c i))

theorem recurrence (d : Nat) (hd : 0 < d) (x c : Row) :
    realizes d x c (fun n => run d (companion d c) x n 0) := by
  constructor
  · intro j hj
    have e := shift d c x j hj 0
    rw [Nat.zero_add] at e
    exact e.symm
  · intro n
    have h := shift d c x (d-1) (by omega) (n+1)
    rw [show n+1+(d-1)=n+d from by omega] at h
    dsimp only
    rw [← h]
    simp only [run, step, companion, if_neg (show ¬ (d-1+1<d) from by omega)]
    apply total_congr
    intro i hi
    exact congrArg (fun z => z * c i) (shift d c x i (List.mem_range.mp hi) n)

theorem certified (k d : Nat) (u x w c : Row) (B D : Mat)
    (hd : 0 < d) (h : check ⟨k,d,u,x,w,B,companion d c,D⟩ = true) :
    realizes d x c (output k B u w) := by
  have eqs : output k B u w = fun n => run d (companion d c) x n 0 :=
    funext (fun n => sound ⟨k,d,u,x,w,B,companion d c,D⟩ hd h n)
  rw [eqs]
  exact recurrence d hd x c

#print axioms GS.certified
end GS

namespace GS
def nonneg (k : Nat) (u : Row) (B : Mat) : Bool :=
  (List.range k).all (fun i => decide (0 ≤ u i) &&
    (List.range k).all (fun j => decide (0 ≤ B i j)))

theorem total_nonneg (is : List Nat) (f : Row)
    (h : ∀ i ∈ is, 0 ≤ f i) : 0 ≤ total is f := by
  induction is with
  | nil => exact Int.le_refl _
  | cons a l ih =>
    change 0 ≤ f a + total l f
    exact Int.add_nonneg (h a (by simp)) (ih fun i hi => h i (by simp [hi]))

theorem populations (k : Nat) (u : Row) (B : Mat) (h : nonneg k u B = true)
    (n : Nat) : ∀ j < k, 0 ≤ run k B u n j := by
  simp only [nonneg, List.all_eq_true, Bool.and_eq_true, decide_eq_true_eq,
    List.mem_range] at h
  induction n with
  | zero => exact fun j hj => (h j hj).1
  | succ n ih =>
    intro j hj
    apply total_nonneg
    intro i hi
    have hx := List.mem_range.mp hi
    exact Int.mul_nonneg (ih i hx) ((h i hx).2 j hj)
#print axioms GS.populations
end GS

namespace GS
theorem unique {d : Nat} {x c : Row} {a b : Nat → Int}
    (ha : realizes d x c a) (hb : realizes d x c b) : a = b := by
  funext n
  induction n using Nat.strongRecOn with
  | ind n ih =>
    by_cases hn : n < d
    · rw [ha.1 n hn, hb.1 n hn]
    · conv => lhs; rw [show n = n-d+d from by omega, ha.2]
      conv => rhs; rw [show n = n-d+d from by omega, hb.2]
      apply total_congr
      intro i hi
      have il := List.mem_range.mp hi
      exact congrArg (fun z => z * c i) (ih (n-d+i) (by omega))
#print axioms GS.unique
end GS
