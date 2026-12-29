import Guard9
namespace Timed
def scale (c : Nat) (b : Token) : Token := { b with copies := c * b.copies }
def times (c : Nat) (e : Event) : Event := ⟨e.wait,scale c e.tok⟩

theorem scale_spawn (c : Nat) (hc : 0 < c) (p : Program) (t : Nat) (b : Token) :
    spawn p t (scale c b) = (spawn p t b).map (times c) := by
  have hf (r : Rule) (x : Regs) :
      fire r t (scale c b) x = (fire r t b x).map (times c) := by
    simp only [fire,scale,Nat.mul_assoc,Nat.mul_eq_zero,Nat.ne_of_gt hc,false_or]
    split <;> simp [times,scale,Nat.mul_assoc]
  simp only [spawn,List.map_flatMap]
  apply congrArg (fun f => List.flatMap f p.rules)
  funext r
  by_cases h : r.src = b.state
  · simp only [show (scale c b).state=b.state from rfl,h,if_true,List.map_flatMap]
    exact congrArg (fun f => List.flatMap f (environments r t b.regs)) (funext (hf r))
  · simp [scale,h]

theorem scale_path (c : Nat) (hc : 0 < c) (p : Program) (t h : Nat) (e : Event) :
    path p t h (times c e) = (c : Int) * path p t h e := by
  induction h generalizing t e with
  | zero =>
    obtain ⟨j,b⟩ := e
    cases j <;> simp [times,path,contribution,scale,Int.mul_assoc]
  | succ h ih =>
    obtain ⟨j,b⟩ := e
    cases j with
    | succ j => exact ih (t+1) ⟨j,b⟩
    | zero =>
      simp only [times,path,scale_spawn c hc,List.map_map]
      generalize spawn p t b = l
      induction l with
      | nil => simp
      | cons e l il =>
        simp only [List.map_cons,List.sum_cons,Function.comp_apply,ih,il,Int.mul_add]

theorem merge (p : Program) (t h j s : Nat) (x : Regs)
    (m n : Nat) (hm : 0 < m) (hn : 0 < n) :
    path p t h ⟨j,s,x,m+n⟩ =
    path p t h ⟨j,s,x,m⟩ + path p t h ⟨j,s,x,n⟩ := by
  have eq (a : Nat) (ha : 0 < a) :
      path p t h ⟨j,s,x,a⟩ = (a : Int) * path p t h ⟨j,s,x,1⟩ := by
    simpa [times,scale] using scale_path a ha p t h ⟨j,s,x,1⟩
  rw [eq (m+n) (by omega),eq m hm,eq n hn,Int.natCast_add,Int.add_mul]
#print axioms Timed.merge
end Timed
