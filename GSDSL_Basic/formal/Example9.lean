import Edges9
namespace GS.Example
open GS
-- a(n+2) = a(n+1) - a(n), a(0)=a(1)=1.
def u : Row := fun i => if i < 2 then 1 else 0
def x : Row := fun _ => 1
def c : Row := fun i => if i = 0 then -1 else 1
def w : Row := fun i => if i = 0 then 1 else if i = 2 then -1 else 0
def D : Mat := fun i j => if i%2 = j then (if i < 2 then 1 else -1) else 0
def es : List (Edge 4) :=
  [⟨0,3,1⟩,⟨1,0,1⟩,⟨1,1,1⟩,⟨2,1,1⟩,⟨3,2,1⟩,⟨3,3,1⟩]
set_option maxRecDepth 4096 in
theorem all_terms : realizes 2 x c (fun n => dot 4 (levels es u n) w) := by
  apply edge_certificate es 2 u x w c D (by decide)
  decide +kernel
#print axioms GS.Example.all_terms
end GS.Example
