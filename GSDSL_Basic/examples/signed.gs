state P()
state R()
state N()
state S()
start 1 as P()
start 1 as R()
at P: emit S() weight 1 after 1 when 1
at R: emit P() weight 1 after 1 when 1
at R: emit R() weight 1 after 1 when 1
at N: emit R() weight 1 after 1 when 1
at S: emit N() weight 1 after 1 when 1
at S: emit S() weight 1 after 1 when 1
observe P: 1
observe N: -1
