view stride 2
state A()
state B()
start 1 as B()
at A: emit A() weight 1 after 1 when 1
at A: emit B() weight 1 after 1 when 1
at B: emit A() weight 1 after 1 when 1
observe A: 1
observe B: 1
