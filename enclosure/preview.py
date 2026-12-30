from model import *
import sys
rear = '--rear' in sys.argv
rest = '--rest' in sys.argv
dock = '--dock' in sys.argv or rest
portrait = '--portrait' in sys.argv or dock
carry = '--carry' in sys.argv or portrait
if carry:
    import model
    H,D=78,21
    if portrait:
        H,W,BASE_WIDTH=111,67,59
        model.BASE_WIDTH=BASE_WIDTH
    model.SLOT=D+.6
    def read_mesh(name):
        data=np.fromfile(OUT/(('dock-' if dock else 'portrait-' if portrait else 'carry-')+name+'.stl'),offset=84,dtype=[('n','<3f'),('v','<9f'),('attr','<u2')])
        return data['v'].reshape(-1,3,3)
    def frame(): return np.concatenate([read_mesh('body'),read_mesh('back')+[0,0,17]])
import numpy as np
from PIL import Image, ImageDraw, ImageFont
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/arial'+('bd' if bold else '')+'.ttf',size)
paper=Image.new('RGB',(1000,600),'#e6e5dc')
d=ImageDraw.Draw(paper)
ink='#242526'
d.rectangle((0,0,999,599),outline=ink,width=8)
d.text((108,87),'MON    /    12 . 07',font=font(36,True),fill=ink)
d.line((110,157,886,157),fill=ink,width=3)
d.text((90,150),'08:26',font=font(224,True),fill=ink)
d.line((110,436,886,436),fill=ink,width=3)
for i in range(7):
    d.rounded_rectangle((110+i*45,475,141+i*45,489),6,fill=ink if i==0 else None,outline=ink,width=2)
d.text((885,480),'I N K M A T E',font=font(28,True),fill=ink,anchor='rm')
for i in range(12):
    a=i*3.14159/6
    d.line([(841+r*cos(a),105+r*sin(a)) for r in (21,30)],ink,4)
d.ellipse((827,91,855,119),fill=ink)
if portrait:
    paper=Image.new('RGB',(600,995),'#cbc9bf')
    d=ImageDraw.Draw(paper)
    d.rectangle((41,65,558,929),fill='#f4f3ec',outline=ink,width=4)
    d.text((300,151),'MON    /    DEC  07',font=font(36,True),fill=ink,anchor='mm')
    d.line((95,205,505,205),ink,3)
    for y,word in [(338,'08'),(577,'26')]:
        d.text((300,y),word,font=font(278,True),fill=ink,anchor='mm')
    d.ellipse((356,731,459,834),fill=ink)
    d.polygon([(42,846),(160,763),(277,836),(339,808),(419,849),(557,802),(557,928),(42,928)],fill=ink)
    d.text((300,885),'I N K M A T E',font=font(26,True),fill='white',anchor='mm')
texture=np.asarray(paper)
size=(2400,1720)
zz=np.full(size[::-1],1e5)
rgb=np.zeros((*zz.shape,3),dtype=np.uint8)
yaw,pitch=radians(27),radians(17)
if rear: yaw,pitch=radians(207),radians(22)
if portrait: yaw,pitch=radians(201 if rear else 18),radians(15)
if dock: yaw,pitch=radians(143 if rear else 28),radians(9)
if rest: yaw,pitch=radians(48 if rear else 22),radians(19 if rear else 11)
right=np.array([cos(yaw),sin(yaw),0])
depth=np.array([-sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),-sin(pitch)])
up=np.cross(right,depth)
def project(p):
    if rest and rear: return (p-[0,10,55])@np.array([right*11,-up*11,depth]).T+[1200,765,0]
    if dock: return (p-[0,10,96])@np.array([right*7.7,-up*7.7,depth]).T+[1200,828,0]
    if portrait: return (p-[0,10,67])@np.array([right*11,-up*11,depth]).T+[1200,837,0]
    scale=13 if carry else 15
    return (p-[0,7,50 if carry else 40])@np.array([right*scale,-up*scale,depth]).T+[1200,818,0]
def draw(t,color,uv=None,flip=True):
    p=project(t)
    x,y=np.maximum(np.floor(p.min(0)[:2]).astype(int),0)
    X,Y=np.minimum(np.ceil(p.max(0)[:2]).astype(int)+1,size)
    if X<=x or Y<=y: return
    v,w=p[1:]-p[0]
    det=v[0]*w[1]-v[1]*w[0]
    if abs(det)<1e-8:return
    j,i=np.ogrid[y:Y,x:X]
    i=i-p[0,0];j=j-p[0,1]
    a=(i*w[1]-j*w[0])/det;b=(j*v[0]-i*v[1])/det
    z=p[0,2]+a*v[2]+b*w[2]
    part=zz[y:Y,x:X]
    mask=(a>=-1e-8)&(b>=-1e-8)&(a+b<=1.0000001)&(z<part)
    part[mask]=z[mask]
    if uv is None:
        n=np.cross(t[1]-t[0],t[2]-t[0]);n/=np.linalg.norm(n) * (-1 if flip else 1)
        light=.72+.31*max(0,n@([.48,.62,.62] if rear else [-.48,-.62,.62]))+.08*n[2]+.045*n[0]
        color=np.clip(np.array(color)*light,0,255)
    else:
        q=uv[0]+np.stack([a[mask],b[mask]],1)@(uv[1:]-uv[0])
        color=texture[q[:,1].astype(int),q[:,0].astype(int)]
    rgb[y:Y,x:X][mask]=color

def place(t): return np.array([(x,*slot(z-D/2,y+H/2)) for x,y,z in t])+[0,0,60 if dock else 0]
if rest:
    data=np.fromfile(OUT/'FolloUp-Stand.stl',offset=84,dtype=[('n','<3f'),('v','<9f'),('attr','<u2')])
    for t in data['v'].reshape(-1,3,3): draw(t.astype(float),[54,102,106],flip=False)
    if not rear:
        for t in read_mesh('mock'): draw(t.astype(float)+[0,5*C,4-5*S],[220,132,67],flip=False)
        face=ring(68,106,5,7)
        back=ring(68,106,5,23)
        mesh=[]
        bridge(mesh,face,back)
        for a,b in edges(face): mesh.append((b,a,(0,0,7)))
        for t in mesh: draw(place(t)+[0,0,4],[246,235,214])
elif dock:
    for name,color in [('stand',[69,83,88]),('mock',[220,132,67])]:
        for t in read_mesh(name): draw(t.astype(float),color,flip=False)
else:
    for t in base(): draw(np.array(t,dtype=float)-[BASE_WIDTH/2,0,0],[69,83,88],flip=False)
if not rest:
    for t in frame(): draw(place(t),[245,238,220])
p=place([(x,y,2.55) for x,y in [(-49.75,30),(49.75,30),(49.75,-30),(-49.75,-30)]])
if portrait: p=place([(x,y,2.55) for x,y in [(-30,49.75),(30,49.75),(30,-49.75),(-30,-49.75)]])
if dock: p+=np.array([0,3.2*S,3.2*C])
if rest: p+=np.array([0,4.4*C,4-4.4*S])
if rear and '--board' in sys.argv:
    # Simplified board envelope only. Thickness is illustrative.
    top=ring(99.5,60,2,5.5)
    board=[(a,b,(0,0,5.5)) for a,b in edges(top)]
    bridge(board,ring(99.5,60,2,2.5),top)
    for t in board: draw(place(t),[46,113,114])
for ids in ([] if rear else [[0,1,2],[2,3,0]]):
    draw(p[ids],None,(np.array([[0,0],[1,0],[1,1],[0,1]])*(np.array(paper.size)-1))[ids])
j,i=np.ogrid[:size[1],:size[0]]
bg=1-.055*(i/size[0]+j/size[1])+.03
for x,y,sx,sy,k in [(1330,1380,820,156,.19),(1200,1400,600,90,.33),(1200,1400,540,70,.35)]:
    if portrait: sx*=.62; y+=120
    if rest and rear: y-=80; sy*=1.45; sx*=1.44; k*=.65
    bg-=k*np.exp(-((i-x)/sx)**4-((j-y-.137*(i-x))/sy)**2)
for k,c in enumerate([235,237,236]):
    rgb[:,:,k]=np.where(zz==1e5,bg*c,rgb[:,:,k])
im=Image.fromarray(rgb).resize((1200,860),Image.Resampling.LANCZOS)
if rest:
    im.crop((290,0,910,860)).save(OUT/('rest-bare.png' if rear else 'rest-loaded.png'))
elif dock:
    im.crop((330,0,870,860)).save(OUT/('dock-rear.png' if rear else 'dock-front.png'))
elif portrait:
    im.crop((310,0,890,860)).save(OUT/('portrait-rear.png' if rear else 'portrait-front.png'))
else: im.save(OUT/(('carry-rear.png' if rear else 'carry-front.png') if carry else
             ('rear-board.png' if '--board' in sys.argv else 'rear.png') if rear else 'preview.png'))



