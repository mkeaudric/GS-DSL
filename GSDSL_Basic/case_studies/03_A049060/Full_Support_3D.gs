# Manually constructed extension of the inferred prime-power graph.
# q=p^e, s=h_2(p^e), r=h_3(p^e).
# The 100-tick stride is a bounded scheduler, tested for n<=1000.
view stride 100
state W(n,a)
state F(n,m,p,q,s,r,a)
start 1 as W(1,1)
at W: emit F(n+1,n+1,2,1,1,1,1) weight 1 after 1 when eq(mod(level,100),0)
at W: emit W(n,a) weight 1 after 1 when le(1,mod(level,100))
at F: emit W(n,a*(r-3*s+3)) weight 1 after 1 when eq(m,1)
at F: emit F(n,exact(m,p),p,q*p,s+q*p,s+q*p+p*p*r,a) weight 1 after 1 when le(2,m)*eq(mod(m,p),0)
at F: emit F(n,m,p+1,1,1,1,a*(r-3*s+3)) weight 1 after 1 when le(2,m)*(1-eq(mod(m,p),0))*le(p*p,m)
at F: emit W(n,a*(r-3*s+3)*(m-1)*(m-1)) weight 1 after 1 when le(2,m)*(1-eq(mod(m,p),0))*(1-le(p*p,m))
observe W: a
