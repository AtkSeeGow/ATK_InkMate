"""Carry v0.2. Python 3, numpy, manifold3d 4.0.0. Dimensions in mm."""
import model as desktop
from model import ring,bridge,save,slot,BASE_WIDTH
from manifold3d import Manifold as M, Mesh, CrossSection as CS, Error
import numpy as np

W,H,D=114,78,21
SEAM=17
POCKET=(103,63)
OFFSET=(0,0)
desktop.SLOT=D+.6
SCREWS=[(x,y) for x in (-48,48) for y in (-35,35)]

def rounded(w,h,r):
    return CS.square((w-2*r,h-2*r),True).offset(r,quality=64)

def prism(w,h,r,z,d):
    return rounded(w,h,r).extrude(d).translate((0,0,z))

def solid(tris):
    v,idx=np.unique(np.array(tris,dtype=np.float32).reshape(-1,3),axis=0,return_inverse=True)
    return M(Mesh(v,idx.reshape(-1,3).astype(np.uint32)))

def triangles(part):
    assert part.status()==Error.NoError and len(part.decompose())==1
    mesh=part.to_mesh()
    return mesh.vert_properties[mesh.tri_verts].astype(float).tolist()

def shell():
    loops=[ring(*POCKET,2,2.4),ring(88,53.4,1,2.4,OFFSET),
           ring(88,53.4,1,1.2,OFFSET),ring(90.4,55.8,2.2,0,OFFSET),
           ring(W-2.4,H-2.4,5.8,0),ring(W,H,7,1.2),ring(W,H,7,SEAM),ring(*POCKET,2,SEAM)]
    m=[]
    for a,b in desktop.edges(loops): bridge(m,a,b)
    body=solid(m)
    lid=prism(W,H,7,0,4)+prism(88,24,6,0,4).translate((0,44,0))
    for x in [-23.5,23.5]:
        lid-=prism(28,6,2.5,-1,6).translate((x,47,0))
    lid-=M.cylinder(6,4.5,-1,48).translate((0,47,-1))
    for x,y in SCREWS:
        body-=M.cylinder(10,1.05,-1,36).translate((x,y,8))
        lid-=M.cylinder(6,1.45,-1,36).translate((x,y,-1))
        lid-=M.cylinder(3,2.8,-1,48).translate((x,y,2.2))
    return body,lid

def frame():
    body,lid=shell()
    return triangles(body)+triangles(lid.translate((0,0,SEAM)))

def base(): return desktop.base()
if __name__=='__main__':
    body,lid=shell()
    stand=solid(base()).translate((-BASE_WIDTH/2,0,0))
    for part in (body,lid.translate((0,0,SEAM))):
        placed=part.mirror((0,0,1)).translate((0,H/2,D/2)).rotate((78,0,0)).translate((0,0,6))
        print('stand overlap mm3', (placed^stand).volume())
        assert (placed^stand).volume()<1e-5
    for name,part in [('body',body),('back',lid),('stand',stand.rotate((0,-90,0)).translate((0,17,BASE_WIDTH/2)))]:
        m=[[tuple(p) for p in t] for t in triangles(part)]
        save('carry-'+name,m)


