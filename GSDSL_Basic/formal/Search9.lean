import Guard9
namespace Timed
abbrev Assignment := List Int
abbrev Domains := List (List Int)
abbrev Template := Assignment → Program

def legal : Domains → Assignment → Prop
  | [], [] => True
  | d::ds, a::as => a ∈ d ∧ legal ds as
  | _, _ => False

def product : Domains → List Assignment
  | [] => [[]]
  | d::ds => d.flatMap (fun a => (product ds).map (List.cons a))

theorem product_spec (ds : Domains) (a : Assignment) :
    a ∈ product ds ↔ legal ds a := by
  induction ds generalizing a with
  | nil => cases a <;> simp [product,legal]
  | cons d ds ih => cases a <;> simp [product,legal,ih]

-- Early rejection does not evaluate later observations on a mismatching branch.
def matchesAt (p : Program) (t : Nat) (q : List Event) : List Int → Bool
  | [] => true
  | y::ys => (q.map (readNow p t)).sum == y && matchesAt p (t+1) (tick p t q) ys

theorem early_ok (p : Program) (t : Nat) (q : List Event) (ys : List Int) :
    matchesAt p t q ys = true ↔ execute p t q ys.length = ys := by
  induction ys generalizing t q with
  | nil => simp [matchesAt,execute]
  | cons y ys ih => simp [matchesAt,execute,ih]

def search (ds : Domains) (build : Template) (ys : List Int) :=
  (product ds).filter fun a => matchesAt (build a) 0 (initial (build a)) ys

def fits (build : Template) (ys : List Int) (a : Assignment) :=
  block (series (build a)) 0 ys.length = ys

theorem exact_search (ds : Domains) (build : Template) (ys : List Int) (a : Assignment) :
    a ∈ search ds build ys ↔ legal ds a ∧ fits build ys a := by
  simp only [search,List.mem_filter,early_ok,product_spec,fits,← trace_eq,trace]

def predict (build : Template) (m h : Nat) (a : Assignment) :=
  (trace (build a) (m+h)).drop m

theorem predict_eq (build : Template) (m h : Nat) (a : Assignment) :
    predict build m h a = block (series (build a)) m h := by
  have len (s j : Nat) : (block (series (build a)) s j).length = j := by
    induction j generalizing s with
    | zero => rfl
    | succ j ih => simp [block,ih]
  have l : (trace (build a) m).length = m := by rw [trace_eq,len]
  rw [predict,extend_trace]
  exact (show (trace (build a) m ++ block (series (build a)) m h).drop m =
    block (series (build a)) m h by
      simpa only [l] using List.drop_left (l₁ := trace (build a) m)
        (l₂ := block (series (build a)) m h))

def forecasts (ds : Domains) (build : Template) (ys : List Int) (h : Nat) :=
  (search ds build ys).map (predict build ys.length h)

theorem exact_forecasts (ds : Domains) (build : Template) (ys : List Int)
    (h : Nat) (z : List Int) :
    z ∈ forecasts ds build ys h ↔
    ∃ a, legal ds a ∧ fits build ys a ∧ block (series (build a)) ys.length h = z := by
  simp only [forecasts,List.mem_map,exact_search,predict_eq,and_assoc]

def agree : List (List Int) → Option (List Int)
  | [] => none
  | z::zs => if zs.all (fun w => w == z) then some z else none

theorem agree_spec (zs : List (List Int)) (z : List Int) :
    agree zs = some z ↔ z ∈ zs ∧ ∀ w ∈ zs, w = z := by
  cases zs with
  | nil => simp [agree]
  | cons x xs =>
    simp only [agree]
    split
    next hx =>
      simp only [List.all_eq_true,beq_iff_eq] at hx
      constructor
      · intro e
        cases e
        exact ⟨by simp,fun w hw => (List.mem_cons.mp hw).elim id (hx w)⟩
      · intro h
        rw [h.2 x (by simp)]
    next hx =>
      simp only [List.all_eq_true,beq_iff_eq] at hx
      constructor
      · simp
      · intro h
        exact False.elim (hx fun w hw =>
          (h.2 w (by simp [hw])).trans (h.2 x (by simp)).symm)

-- The hidden program must be represented and must fit the observations.
theorem consensus (ds : Domains) (build : Template) (ys : List Int)
    (h : Nat) (z : List Int) (a : Assignment)
    (ha : legal ds a) (hf : fits build ys a)
    (hc : agree (forecasts ds build ys h) = some z) :
    block (series (build a)) ys.length h = z :=
  ((agree_spec _ _).mp hc).2 _ ((exact_forecasts _ _ _ _ _).mpr ⟨a,ha,hf,rfl⟩)

theorem refine (ds : Domains) (build : Template) (ys more : List Int)
    (a : Assignment) :
    a ∈ search ds build (ys ++ more) ↔ a ∈ search ds build ys ∧
      predict build ys.length more.length a = more := by
  have len (s j : Nat) : (block (series (build a)) s j).length = j := by
    induction j generalizing s with
    | zero => rfl
    | succ j ih => simp [block,ih]
  simp only [exact_search,fits,List.length_append,split_block,Nat.zero_add,predict_eq,
    and_assoc]
  apply and_congr_right
  intro _
  constructor
  · intro he
    constructor
    · have e := congrArg (List.take ys.length) he
      simpa [List.take_append,len] using e
    · have e := congrArg (List.drop ys.length) he
      simpa [List.drop_append,len] using e
  · rintro ⟨e1,e2⟩
    rw [e1,e2]


-- Characterize the strongest nonvacuous block guarantee within the template.
theorem maximal (ds : Domains) (build : Template) (ys : List Int) (h : Nat) (z : List Int) :
    agree (forecasts ds build ys h) = some z ↔
    (∃ a, legal ds a ∧ fits build ys a) ∧
    ∀ a, legal ds a → fits build ys a → block (series (build a)) ys.length h = z := by
  constructor
  · intro out
    obtain ⟨a,ha,hf,_⟩ := (exact_forecasts _ _ _ _ _).mp ((agree_spec _ _).mp out).1
    exact ⟨⟨a,ha,hf⟩, fun b hb hf' => consensus ds build ys h z b hb hf' out⟩
  · rintro ⟨⟨a,ha,hf⟩, hall⟩
    apply (agree_spec _ _).mpr
    constructor
    · exact (exact_forecasts _ _ _ _ _).mpr ⟨a,ha,hf,hall a ha hf⟩
    · intro w hw
      obtain ⟨b,hb,hf',he⟩ := (exact_forecasts _ _ _ _ _).mp hw
      exact he.symm.trans (hall b hb hf')

theorem counterexample (ds : Domains) (build : Template) (ys : List Int) (h : Nat)
    (nonempty : ∃ a, legal ds a ∧ fits build ys a)
    (abstain : agree (forecasts ds build ys h) = none) (z : List Int) :
    ∃ a, legal ds a ∧ fits build ys a ∧ block (series (build a)) ys.length h ≠ z := by
  classical
  apply Classical.byContradiction
  intro no
  have someZ : agree (forecasts ds build ys h) = some z :=
    (maximal ds build ys h z).mpr ⟨nonempty, fun a ha hf =>
      Classical.byContradiction fun bad => no ⟨a,ha,hf,bad⟩⟩
  rw [abstain] at someZ
  contradiction

#print axioms Timed.exact_search
#print axioms Timed.exact_forecasts
#print axioms Timed.consensus
#print axioms Timed.refine
#print axioms Timed.maximal
#print axioms Timed.counterexample
end Timed
