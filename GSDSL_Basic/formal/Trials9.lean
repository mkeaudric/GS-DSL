import Search9
import Merge9
open Timed
namespace Trial
def reg (x : Regs) (j : Nat) := x[j]?.getD 0
def one : Eval Int := fun _ _ => 1
def unitW : Eval Nat := fun _ _ => 1

-- The first three holes follow the lexicographic order bias, inc, mult.
def parity (a : Assignment) : Program :=
  let bias := reg a 0
  let inc := reg a 1
  let mult := reg a 2
  let lag := (reg a 3).toNat - 1
  { seeds := [⟨0,[1,0],1⟩], observe := fun _ => one,
    rules := [
      ⟨0,0,0,none,one,unitW,fun _ x => [reg x 0 + inc, reg x 1 + 1]⟩,
      ⟨0,1,lag,none,fun _ x => if reg x 1 % 2 = 0 then 1 else 0,
        fun _ x => (bias + reg x 0).toNat, fun _ x => x⟩,
      ⟨1,0,0,none,one,fun _ _ => mult.toNat,fun _ x => [reg x 0+1,reg x 1]⟩] }

def ranges (a : Assignment) : Program :=
  let delay := reg a 0
  let hi := reg a 1
  let lo := reg a 2
  let mul := reg a 3
  { seeds := [⟨0,[1],1⟩],
    rules := [⟨0,0,delay.toNat-1,some (fun _ _ => lo,fun _ x => reg x 0 % 3 + hi),
       fun t x => if (reg x 1 + (t : Int)) % 2 = 0 then -1 else 0,
       fun _ _ => mul.toNat, fun _ x => [reg x 1]⟩],
    observe := fun _ t x => reg x 0 - (t : Int) }

def hidden (a : Assignment) : Program :=
  let d := reg a 0
  let j := reg a 1
  let m := reg a 2
  { seeds := [⟨0,[],1⟩], observe := fun _ => one,
    rules := [
      ⟨0,0,0,none,one,unitW,fun _ _ => []⟩,
      ⟨0,1,d.toNat-1,none,fun t _ => if (t : Int) = j then 1 else 0,
        fun _ _ => m.toNat,fun _ _ => []⟩,
      ⟨1,1,0,none,one,unitW,fun _ _ => []⟩] }

def base : Domains := [[0,1,2],[1,2,3],[1,2,3]]
def tasks : List (String × Domains × Template) :=
  [("parity",base,parity),("delay",base ++ [[1,2,3]],parity),
   ("range",[[1,2,3],[0,1,2,3],[-1,0,1],[1,2]],ranges),
   ("hidden",[[1,2,3],[4,5,6,7,8],[1,2]],hidden)]

-- Small certificates reduced by the kernel, with neither native_decide nor axioms.
set_option maxHeartbeats 1200000 in
theorem delayed : trace (hidden [2,4,2]) 9 = [1,1,1,1,1,1,3,3,3] := by decide +kernel
theorem empty : search [[]] parity [] = [] := by decide +kernel
theorem zero_holes : search [] parity [] = [[]] := by decide +kernel
theorem duplicates : search [[0,0]] parity [] = [[0],[0]] := by decide +kernel
theorem clash : agree (forecasts [[1,2],[0],[2]] hidden [1] 2) = none := by decide +kernel
theorem same : agree (forecasts [[1,2],[4],[2]] hidden [1] 2) = some [1,1] := by decide +kernel
theorem single : search [[1,2],[0],[2]] hidden [1,3] = [[1,0,2]] := by decide +kernel
theorem no_match : agree (forecasts [[1],[0],[2]] hidden [2] 1) = none := by decide +kernel
end Trial

def benchmark : IO Unit := do
  for (name,ds,build) in Trial.tasks do
    let pool := product ds
    let rows := pool.map fun a => trace (build a) 11
    for (a,ys) in pool.zip rows do
      IO.println s!"T|{name}|{a}|{ys}"
    for m in [2,5,8] do
      let queries := ((rows.map (·.take m)).eraseDups) ++ [List.replicate m (-777)]
      for ys in queries do
        let sol := search ds build ys
        let fs := forecasts ds build ys 3
        let out := match agree fs with
          | none => "null"
          | some v => toString v
        IO.println s!"Q|{name}|{ys}|{sol}|{fs}|{out}"

-- A small command-line driver for the same verified search. Argument parsing
-- and presentation are outside the proof. The guarded limit applies to this UI.
def main (args : List String) : IO Unit := do
  if args.isEmpty then return ← benchmark
  let family :: hs :: values := args |
    throw (IO.userError "usage: Trials9.lean FAMILY H TERM ...")
  let some h := hs.toNat? | throw (IO.userError "H must be a natural number")
  let some ys := values.mapM String.toInt? | throw (IO.userError "invalid integer")
  if ys.length+h > 18 then
    throw (IO.userError "demo limit exceeded: prefix + horizon must be at most 18")
  let some (_,ds,b) := Trial.tasks.find? (fun v => v.1 == family) |
    throw (IO.userError "family must be parity, delay, range or hidden")
  let sol := search ds b ys
  let fs := forecasts ds b ys h
  IO.println s!"survivors={sol.length}"
  match agree fs with
  | some z => IO.println s!"forced={z}"
  | none =>
    match sol.zip fs with
    | [] => IO.println "no fitting assignment"
    | (a,z)::rest =>
      let some (a',z') := rest.find? (fun x => x.2 != z) |
        throw (IO.userError "inconsistent forecast list")
      IO.println s!"ambiguous: {a} gives {z} and {a'} gives {z'}"
