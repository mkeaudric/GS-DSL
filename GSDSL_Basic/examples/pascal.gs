state T(r,k)
start 1 as T(0,0)
at T: emit T(r+1,k) weight 1 after 1 when 1
at T: emit T(r+1,k+1) weight 1 after 1 when 1
observe T: eq(k,floor(r,2))
