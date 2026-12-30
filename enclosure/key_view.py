from PIL import Image, ImageDraw,ImageFont
import numpy as np
from pathlib import Path
root=Path(__file__).parent
im=Image.new('RGB',(1100,560),'#f3f4f1')
d=ImageDraw.Draw(im)
def label(x,y,s,sz=23,c='#213338'):
    d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',sz),fill=c,anchor='mm')
for k,name in enumerate(['dock-body','dock-v041-body']):
    data=np.fromfile(root/(name+'.stl'),offset=84,dtype=[('n','<3f'),('v','<9f'),('attr','<u2')])['v'].reshape(-1,3,3)
    top=99+k*235
    label(106,top+68,['v0.4','v0.4.1'][k])
    def xy(y,z):return (int(190+17*(50.5-y)),int(top+9*z))
    for t in data:
        if np.allclose(t[:,0],33.5):
            d.polygon([xy(y,z) for x,y,z in t],fill='#325059')
    for y,n in [(34.2,'PWR'),(24.2,'BOOT')]:
        x,z=xy(y,7)
        label(x,top-23,n)
        d.rounded_rectangle((x-28,z-11,x+28,z+11),6,fill='#f4a24d' if k or n=='PWR' else None,outline='#f4a24d',width=3)
    label(254,top+124,'TOP',16,'#f3f4f1')
    label(897,top+124,'USB END  >',16,'#f3f4f1')
label(550,30,'RIGHT SIDE    /    Nominal key positions',25)
label(550,526,'22 x 8.4 mm     /     Shared opening',22)
im.save(root/'dock-keys.png')
