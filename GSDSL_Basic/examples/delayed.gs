state A()
state B()
start 1 as A()
at A: emit A() weight 1 after 1 when 1
at A: emit B() weight 2 after 2 when eq(level,4)
at B: emit B() weight 1 after 1 when 1
observe A: 1
observe B: 1
