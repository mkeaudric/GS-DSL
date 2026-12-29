view stride 10
state Q(x,s)
start 1 as Q(1,2)
at Q: emit Q(10*x,1000*s) weight 1 after 1 when eq(mod(level,10),0)
at Q: emit Q(x+le(1*pow(x+1,3),s),s) weight 1 after 1 when le(1,mod(level,10))
observe Q: mod(x,10)
