from model import ring, bridge, edges, save
loops=[ring(61.4,101,2,1),ring(56,94,1,1),ring(56,94,1,0),
       ring(67,111,5,0),ring(67,111,5,2),ring(61.4,101,2,2)]
m=[]
for a,b in edges(loops): bridge(m,a,b)
save('portrait-fit',m)
