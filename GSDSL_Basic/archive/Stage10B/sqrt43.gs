state Q(r0,r1,r2)
start 1 as Q(0,1,6)
at Q: emit Q((r1*r2-r0),exact(43-(r1*r2-r0)*(r1*r2-r0),r1),floor(6+(r1*r2-r0),exact(43-(r1*r2-r0)*(r1*r2-r0),r1))) weight 1 after 1 when 1
observe Q: r2
