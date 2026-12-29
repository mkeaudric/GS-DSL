import Core9
open GS

/-- Flat canonical record k d u x w c B D, all entries exact signed integers. -/
def validate (v : Array Int) : Bool := Id.run do
  if v.size < 2 then return false
  let k := v[0]!.toNat
  let d := v[1]!.toNat
  if k == 0 || d == 0 || v.size != 2+2*k+2*d+k*k+k*d then return false
  let u : Row := fun i => v[2+i]!
  let x : Row := fun i => v[2+k+i]!
  let w : Row := fun i => v[2+k+d+i]!
  let c : Row := fun i => v[2+2*k+d+i]!
  let off := 2+2*k+2*d
  let B : Mat := fun i j => v[off+i*k+j]!
  let D : Mat := fun i j => v[off+k*k+i*d+j]!
  return nonneg k u B && check ⟨k,d,u,x,w,B,companion d c,D⟩

def main (args : List String) : IO Unit := do
  for name in args do
    let mut yes := 0
    let mut no := 0
    for line in (← IO.FS.lines name) do
      let some xs := (line.splitOn " ").mapM String.toInt?
        | throw (IO.userError "Invalid integer in audit file")
      if validate xs.toArray then yes := yes + 1 else no := no + 1
    IO.println s!"{name} accepted={yes} rejected={no}"
    let expectReject := (name.splitOn "mutated").length > 1
    if yes + no == 0 || (if expectReject then yes != 0 else no != 0) then
      throw (IO.userError "Unexpected verdict")
