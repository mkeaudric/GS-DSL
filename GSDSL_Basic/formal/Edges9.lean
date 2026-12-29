import Core9

namespace GS
/- A finite list of individual weighted emissions. Both endpoints are in range.
   The graph may contain loops, zero weights, and parallel emissions. -/
structure Edge (k : Nat) where
  src : Fin k
  dst : Fin k
  copies : Nat

def weight {k : Nat} (e : Edge k) (j : Nat) : Int :=
  if e.dst.val = j then e.copies else 0

def aggregate {k : Nat} : List (Edge k) → Mat
  | [] => fun _ _ => 0
  | e :: es => fun i j =>
    (if i == e.src.val then weight e j else 0) + aggregate es i j

def emit {k : Nat} (v : Row) : List (Edge k) → Row
  | [] => fun _ => 0
  | e :: es => fun j => v e.src.val * weight e j + emit v es j

def levels {k : Nat} (es : List (Edge k)) (u : Row) : Nat → Row
  | 0 => u
  | n+1 => emit (levels es u n) es

theorem emit_eq {k : Nat} (v : Row) (es : List (Edge k)) :
    emit v es = step k v (aggregate es) := by
  funext j
  induction es with
  | nil =>
    have hz : ∀ l : List Nat, total l (fun _ => 0) = 0 := by
      intro l
      induction l with
      | nil => rfl
      | cons i l ih => simp [total] at *; exact ih
    simp only [emit, step, aggregate, Int.mul_zero]
    exact (hz _).symm
  | cons e es ih =>
    have single (i : Nat) :
        v i * (if i == e.src.val then weight e j else 0) =
        v i * (if i == e.src.val then 1 else 0) * weight e j := by
      split <;> simp
    simp only [emit, ih, step, aggregate, Int.mul_add, single, total_add]
    rw [← total_mul, pick, if_pos e.src.isLt]

theorem levels_eq {k : Nat} (es : List (Edge k)) (u : Row) (n : Nat) :
    levels es u n = run k (aggregate es) u n := by
  induction n with
  | zero => rfl
  | succ n ih => rw [levels, ih, emit_eq, run]

theorem edge_certificate {k : Nat} (es : List (Edge k)) (d : Nat)
    (u x w c : Row) (D : Mat) (hd : 0 < d)
    (h : check ⟨k,d,u,x,w,aggregate es,companion d c,D⟩ = true) :
    realizes d x c (fun n => dot k (levels es u n) w) := by
  simp only [levels_eq]
  exact certified k d u x w c (aggregate es) D hd h

#print axioms GS.edge_certificate
end GS
