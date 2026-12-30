"""InkMate Dock v0.4. All units mm. x right, y up, z toward rear."""
from portrait import M, prism, solid, triangles, save, np, SCREWS, H,D,SEAM
from model import edges,bridge,ring,S,C
from math import radians,cos,sin

LIFT=66
USB_Z=7.0
PWR_Y=34.2
LED=(28,18.2)

def box(size,xyz):
    return M.cube(size,True).translate(xyz)

def side(width,height,x,y,z):
    return prism(height,width,1.2,-5,10).rotate((0,90,0)).translate((x,y,z))

def shell():
    offset=(0,3.2)
    loops=[ring(61.4,101,2,2.4),ring(56,91,1,2.4,offset),ring(56,91,1,1.2,offset),
           ring(58.4,93.4,2.2,0,offset),ring(64.6,108.6,3.8,0),
           ring(67,111,5,1.2),ring(67,111,5,17),ring(61.4,101,2,17)]
    m=[]
    for a,b in edges(loops): bridge(m,a,b)
    body=solid(m)
    body-=prism(16,10.4,1.6,-6,12).rotate((90,0,0)).translate((0,-53,USB_Z))
    body-=side(10,6.6,32,PWR_Y,6.6)
    body-=side(17,7,-32,29.28,7)
    # Internal clearance for adjacent BOOT actuator.
    body-=box((2,7,6),(30.9,24.2,7))
    lid=prism(67,111,5,0,4)+prism(48,24,7,0,4).translate((0,60.5,0))
    lid-=prism(30,9,4.4,-1,6).translate((0,64,0))
    lid-=prism(4,6.5,1.9,-1,6).translate((*LED,0))
    for x,y in SCREWS:
        body-=M.cylinder(10,.825,-1,36).translate((x,y,8))
        lid-=M.cylinder(6,1.15,-1,36).translate((x,y,-1))
        lid-=M.cylinder(3,2.1,-1,48).translate((x,y,2.2))
    active=prism(53.24,87.9,.01,-1,5).translate((0,3.2,0))
    assert (active^body).volume()<1e-5
    return body,lid

def place(part):
    return part.mirror((0,0,1)).translate((0,H/2,D/2)).rotate((78,0,0)).translate((0,0,LIFT))

def stand():
    # Two cheeks joined at the front only. Centre remains clear to rear.
    def p(u,v): return (C*u+S*v,LIFT-S*u+C*v)
    outline=[(-29,0),(47,0),(47,5),(25,9),p(17,16),p(10.95,16),
             p(10.95,0),p(-10.95,0),p(-10.95,6),p(-16,6),(-20,9),(-29,5)]
    from manifold3d import CrossSection
    cheek=CrossSection([outline]).extrude(14).rotate((90,0,90))
    return cheek.translate((-29,0,0))+cheek.translate((15,0,0))+box((56,10,5),(0,-24,2.5))

def cable():
    plug=box((14,35,9),(0,-67.5,USB_Z))
    a=np.array([0,C*(USB_Z-D/2)-S*29.5,LIFT-S*(USB_Z-D/2)-C*29.5])
    pts=[a+np.array([0,20*(C-cos(radians(t))),20*(-S-sin(radians(t)))]) for t in range(-12,91,3)]
    pts.append(pts[-1]+[0,55,0])
    wire=M.sphere(2,16).translate(pts[0])
    for v,w in zip(pts,pts[1:]):
        wire+=M.batch_hull([M.sphere(2,16).translate(q) for q in (v,w)])
    return plug,wire

if __name__=='__main__':
    body,lid=shell()
    cradle=stand()
    plug,wire=cable()
    assembly=body+lid.translate((0,0,17))
    print('stand',cradle.bounding_box(),'wire',wire.bounding_box())
    for label,a,b in [('plug',assembly,plug),('case/stand',place(assembly),cradle),
                      ('cable/stand',place(plug)+wire,cradle),('power',body,box((7,5,4),(33,34.2,6.6)))]:
        overlap=(a^b).volume()
        print(label,overlap)
        assert abs(overlap)<1e-4
    assert wire.bounding_box()[2]>0
    for name,part in [('body',body),('back',lid),('stand',cradle),('mock',place(plug)+wire),
                      ('usb-test',body^box((67,14,17),(0,-49,8.5)))]:
        t=triangles(part)
        save('dock-'+name,[[tuple(p) for p in face] for face in t])

