state Q(r,k,v)
start 1 as Q(0,0,1)
at Q: emit Q(r,k+1,exact(v*(r-k),k+1)) weight 1 after 1 when le(k+1,r)
at Q: emit Q(r+1,0,1) weight 1 after 1 when eq(k,r)
observe Q: v
