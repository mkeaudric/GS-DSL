view stride 20
view stride 100
state W(x)
state S(x)
state M(x,e,b,z)
start 1 as W(61)
at W: emit S(x+1) weight 1 after 1 when eq(mod(level,2000),0)
at W: emit W(x) weight 1 after 50 when le(1,mod(level,2000))*le(mod(level,2000),1950)
at W: emit W(x) weight 1 after 1 when le(1951,mod(level,2000))
at S: emit S(x+1) weight 1 after 1 when eq(prime(x),0)
at S: emit M(x,exact(x-1,gcd(x-1,3)),3,1) weight 1 after 1 when prime(x)
at M: emit M(x,floor(e,2),mod(b*b,x),mod(z*(1+mod(e,2)*(b-1)),x)) weight 1 after 1 when le(1,e)
at M: emit W(x) weight 1 after 1 when eq(e,0)*(eq(eq(z,1),1)*eq(gcd(x-1,3),3))
at M: emit S(x+1) weight 1 after 1 when eq(e,0)*(1-(eq(eq(z,1),1)*eq(gcd(x-1,3),3)))
observe W: x
observe S: exact(0,le(1,mod(level,2000)))
observe M: exact(0,le(1,mod(level,2000)))
