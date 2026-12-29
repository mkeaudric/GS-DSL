state H(k)
start 1 as H(0)
at H: emit H(k+1) weight 1 after 1 when 1
at H: emit H(k) weight 1 after 1 when 1
at H: emit H(k-1) weight 1 after 1 when le(1,k)
observe H: eq(k,0)
