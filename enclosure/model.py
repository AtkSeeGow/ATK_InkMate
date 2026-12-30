"""InkMate v0.1, millimetres. Run python model.py to rebuild both STLs."""
from math import sin, cos, radians, sqrt
from collections import Counter
from pathlib import Path
import struct

W,H,D = 112,74,14
POCKET = (101.5,61.2)
WINDOW = (88,53.4)
OFFSET = (0,0)  # display centre relative to board centre, right/up
ANGLE = radians(12)
S,C = sin(ANGLE),cos(ANGLE)
SLOT = D + .6
BASE_WIDTH = 84
OUT = Path(__file__).parent

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def normal(t): return cross(sub(t[1],t[0]),sub(t[2],t[0]))
def dot(a,b): return sum(x*y for x,y in zip(a,b))

def ring(w,h,r,z,offset=(0,0)):
    p=[]
    for k,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for i in range(17):
            a=radians(90*k+i*90/16)
            p.append((sx*(w/2-r)+r*cos(a)+offset[0],sy*(h/2-r)+r*sin(a)+offset[1],z))
        if k in (1,3):
            p.extend([(sx*w/2,y,z) for y in (sy*24,-sy*24)])
    return p

def edges(p): return zip(p,p[1:]+p[:1])
def bridge(mesh,a,b):
    for (u,v),(s,t) in zip(edges(a),edges(b)):
        mesh.extend([(u,v,t),(u,t,s)])

def frame():
    m=[]
    loops=[ring(*POCKET,2,2.4),ring(*WINDOW,1,2.4,OFFSET),
           ring(*WINDOW,1,1.2,OFFSET),ring(WINDOW[0]+2.4,WINDOW[1]+2.4,2.2,0,OFFSET),
           ring(W-2.4,H-2.4,4.8,0),ring(W,H,6,1.2)]
    inner,outer=loops[0],loops[-1]
    for a,b in zip(loops,loops[1:]): bridge(m,a,b)
    # Low side edges leave access to both sides of the PCB.
    def lift(p,z): return (*p[:2],z)
    def panel(p):
        centre=tuple(sum(q)/len(p) for q in zip(*p))
        m.extend((u,v,centre) for u,v in edges(p))
    for (a,b),(c,d) in zip(edges(outer),edges(inner)):
        low=abs(a[1]-b[1])>46
        z=2.8 if low else D
        A,B,E,F=[lift(p,z) for p in [a,b,c,d]]
        def step(p): return [lift(p,2.8)] if not low and abs(p[1])==24 else []
        panel([a,b,*step(b),B,A,*step(a)])
        panel([d,c,*step(c),E,F,*step(d)])
        panel([A,B,F,E])
        if step(a): panel([lift(a,2.8),A,E,lift(c,2.8)])
        if step(b): panel([B,lift(b,2.8),lift(d,2.8),F])
    return m

# Side profile in desk coordinates (rearward, up). Slot floor is perpendicular to frame.
def slot(u,v=0): return (u*C+v*S,6-u*S+v*C)
def rim(u): return slot(u,(10-6+u*S)/C)
def base():
    p=[(-16,0),(27,0),(28,1),(28,8),(26,10),rim(SLOT/2),
       slot(SLOT/2),slot(-SLOT/2),rim(-SLOT/2),(-15,10),(-17,8),(-17,1)]
    a=[(0,*v) for v in p]
    b=[(BASE_WIDTH,*v) for v in p]
    m=[]
    bridge(m,a,b)
    ids=list(range(len(p)))
    def turn(i,j,k): return normal((a[i],a[j],a[k]))[0]
    while len(ids)>2:
        for n,j in enumerate(ids):
            i,k=ids[n-1],ids[(n+1)%len(ids)]
            if turn(i,j,k)>0 and not any(min(turn(i,j,l),turn(j,k,l),turn(k,i,l))>=0 for l in ids if l not in (i,j,k)):
                m.extend([(a[k],a[j],a[i]),(b[i],b[j],b[k])])
                ids.pop(n)
                break
        else: raise ValueError('Invalid profile')
    return m

def save(name,m):
    counts=Counter((a,b) for t in m for a,b in edges(t))
    assert all(n==1 and counts[b,a]==1 for (a,b),n in counts.items())
    volume=sum(dot(t[0],normal(t)) for t in m)/6
    assert volume>0
    print(name,len(m),'triangles',round(volume/1000,2),'cm3')
    with (OUT/(name+'.stl')).open('wb') as f:
        f.write(struct.pack('<80sI',b'InkMate v0.1 mm',len(m)))
        for t in m:
            v=normal(t)
            length=sqrt(dot(v,v))
            f.write(struct.pack('<12fH',*(x/length for x in v),*t[0],*t[1],*t[2],0))
if __name__=='__main__':
    save('frame',frame())
    save('stand',[[(y,z,x) for x,y,z in t] for t in base()])


