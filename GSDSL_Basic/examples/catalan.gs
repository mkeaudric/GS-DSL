state H(k)
start 1 as H(0)
at H: for j in range(0,k+2): emit H(j) weight 1 after 1 when 1
observe H: 1
