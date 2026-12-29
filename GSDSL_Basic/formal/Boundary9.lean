import Search9
namespace Timed
-- A single self-loop can implement a finite table as a sum of equality
-- indicators in 'level'. This is a mathematical construction, not a solver.
def clock (f : Nat → Int) : Program :=
  { seeds := [⟨0,[],1⟩],
    rules := [⟨0,0,0,none,fun _ _ => 1,fun _ _ => 1,fun _ _ => []⟩],
    observe := fun _ t _ => f t }

theorem clock_step (f : Nat → Int) (t : Nat) :
    tick (clock f) t (initial (clock f)) = initial (clock f) := by
  simp [clock,tick,initial,advance,spawn,environments,fire]

theorem clock_run (f : Nat → Int) (t h : Nat) :
    execute (clock f) t (initial (clock f)) h = block f t h := by
  induction h generalizing t with
  | zero => rfl
  | succ h ih =>
    rw [execute,clock_step,ih,block]
    simp [clock,initial,readNow,contribution]

def table : List Int → Nat → Int
  | [],_ => 0
  | a::_,0 => a
  | _::xs,j+1 => table xs j

theorem table_eq (ys : List Int) : block (table ys) 0 ys.length = ys := by
  induction ys with
  | nil => rfl
  | cons y ys ih =>
    rw [List.length_cons,block,block_shift (table (y::ys)) (table ys) 1 ys.length
      (fun i => by rw [Nat.add_comm]; rfl),ih]
    rfl

theorem arbitrary_extension (ys zs : List Int) :
    ∃ p, trace p ys.length = ys ∧ trace p (ys.length + zs.length) = ys ++ zs := by
  refine ⟨clock (table (ys++zs)), ?_⟩
  have ok : trace (clock (table (ys++zs))) (ys.length+zs.length) = ys ++ zs := by
    rw [trace,clock_run,← List.length_append,table_eq]
  refine ⟨?_,ok⟩
  rw [extend_trace] at ok
  have len (f : Nat → Int) (s h : Nat) : (block f s h).length = h := by
    induction h generalizing s with
    | zero => rfl
    | succ h ih => simp [block,ih]
  have first := congrArg (List.take ys.length) ok
  simpa [trace_eq,List.take_append,len] using first

#print axioms Timed.arbitrary_extension
end Timed
