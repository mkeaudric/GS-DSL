state A(x)
state B(x)
state I()
start 1 as A(1)
start 1 as I()
at I: emit B(1) weight 1 after 1 when 1
at A: emit A(2*x) weight 1 after 2 when 1
at B: emit B(3*x) weight 1 after 2 when 1
observe A: x
observe B: x
