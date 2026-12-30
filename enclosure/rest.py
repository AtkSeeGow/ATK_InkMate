"""Universal portrait rest, dimensions in mm."""
from manifold3d import CrossSection
from dock import box, C,S, cable,place
from portrait import triangles,save

def tilt(u,v):
    return (C*u+S*v,70-S*u+C*v)

profile=[(-32,0),(50,0),(50,4),(47,7),(32,7),
         tilt(19,41),tilt(17,43),tilt(12.5,43),tilt(12.5,0),
         tilt(-12.5,0),tilt(-12.5,4),tilt(-16,4),tilt(-18,2),
         (-22,7),(-29,7),(-32,4)]
opening=[(-14,11),(23,11),(12,45),(5,54),(-2,54),(-10,43)]
cut=CrossSection([opening]).offset(-3).offset(3,quality=32)
side=(CrossSection([profile])-cut).extrude(12).rotate((90,0,90))
rest=side.translate((-29,0,0))+side.translate((17,0,0))+box((54,11,5),(0,-24,2.5))
def check(a):
    assert abs((a ^ rest).volume())<.0001
for w in [62,74.84]:
    for t in (11,13,16,20,24):
        case=box((w,t,108),(0,12.5-t/2,54)).rotate((-12,0,0)).translate((0,0,70))
        check(case)
plug,wire=cable()
for dx in (-8,0,8):
    for u in [-6,0,8]:
        lead=(place(plug)+wire).translate((dx,u*C,4-u*S))
        check(lead)
        assert lead.bounding_box()[2]>0
print(rest.bounding_box())
save('FolloUp-Stand',[[tuple(p) for p in t] for t in triangles(rest)])
