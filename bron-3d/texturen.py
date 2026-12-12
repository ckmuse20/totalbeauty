import numpy as np, random, math
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance
R=random.Random(7); out='/home/user/work3d/tex/'
# --- licht eiken laminaat: 1024x1024 = 2m x 2m, planken 20cm breed x 1.2m lang
W=1024; img=np.zeros((W,W,3),np.float32)
ys,xs=np.mgrid[0:W,0:W].astype(np.float32)
pw=W/10
base=np.array([196,160,118],np.float32)
for i in range(10):
    x0=int(i*pw); x1=int((i+1)*pw)
    off=R.random()*W
    seg=W*0.6
    for j in range(-1,3):
        y0=int(off+j*seg)%W
        tint=np.array([R.uniform(-14,10),R.uniform(-12,8),R.uniform(-10,6)],np.float32)
        sub=slice(x0,x1)
        for yy in range(int(seg)):
            pass
    # grain per plank
    ph=R.random()*100
    g=np.sin((xs[:,x0:x1]*1.3+np.sin(ys[:,x0:x1]*0.006+ph)*5+np.sin(ys[:,x0:x1]*0.05+ph)*0.8)*0.5+ph)*0.5+0.5
    n=np.sin(ys[:,x0:x1]*0.03+xs[:,x0:x1]*0.2+ph*3)*0.5+0.5
    v=R.uniform(-14,12); col=base+np.array([v,v*0.85,v*0.7])
    shade=(g*0.07+n*0.03-0.05)
    img[:,x0:x1]=col*(1+shade[...,None])
# eindnaden en langsnaden
im=Image.fromarray(np.clip(img,0,255).astype(np.uint8))
d=ImageDraw.Draw(im)
for i in range(11):
    x=int(i*pw); d.line([(x,0),(x,W)],fill=(150,118,84),width=2)
for i in range(10):
    x0=int(i*pw); x1=int((i+1)*pw); off=R.randint(0,W)
    for j in range(3):
        y=(off+j*int(W*0.6))%W; d.line([(x0,y),(x1,y)],fill=(150,118,84),width=2)
im=im.filter(ImageFilter.GaussianBlur(0.6))
im.save(out+'vloer.jpg',quality=86)
# --- bladsprite (RGBA) voor hangplanten/klimop
S=256; leaf=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(leaf)
for k in range(9):
    cx,cy=R.randint(40,216),R.randint(40,216); a=R.uniform(0,math.tau); L=R.randint(50,80); w=L*0.45
    pts=[]
    for t in np.linspace(0,1,24):
        r=math.sin(math.pi*t)*w/2
        pts.append((t*L,r))
    pts+= [(t, -r) for t,r in pts[::-1]]
    c=(R.randint(50,90),R.randint(110,150),R.randint(45,75),255)
    rot=[(cx+(x-L/2)*math.cos(a)-y*math.sin(a), cy+(x-L/2)*math.sin(a)+y*math.cos(a)) for x,y in pts]
    d.polygon(rot,fill=c)
    d.line([rot[0],rot[len(rot)//2]],fill=(c[0]+30,c[1]+30,c[2]+20,255),width=2)
leaf.save(out+'blad.png')
# --- plantenwand (dicht groen) 1024x512 = 3m x 1.5m
PW,PH=1024,768; pw_=Image.new('RGB',(PW,PH),(32,58,30)); d=ImageDraw.Draw(pw_)
for k in range(5200):
    cx,cy=R.randint(-20,PW+20),R.randint(-20,PH+20); a=R.uniform(0,math.tau); L=R.randint(18,46); w=L*R.uniform(0.35,0.6)
    pts=[(t*L, math.sin(math.pi*t)*w/2) for t in np.linspace(0,1,10)]; pts+= [(x,-y) for x,y in pts[::-1]]
    g=R.randint(85,165); c=(int(g*R.uniform(0.35,0.6)),g,int(g*R.uniform(0.3,0.5)))
    if R.random()<0.08: c=(min(255,c[0]+60),min(255,c[1]+50),c[2]+10)
    rot=[(cx+x*math.cos(a)-y*math.sin(a), cy+x*math.sin(a)+y*math.cos(a)) for x,y in pts]
    d.polygon(rot,fill=c)
pw_=pw_.filter(ImageFilter.GaussianBlur(0.5)); pw_.save(out+'plantenwand.jpg',quality=84)
# --- leer met ruitstiksel 512
L=Image.new('RGB',(512,512),(139,90,43)); a=np.array(L).astype(np.float32)
nz=np.random.default_rng(3).normal(0,5,(512,512,1)); a=np.clip(a+nz,0,255)
L=Image.fromarray(a.astype(np.uint8)); d=ImageDraw.Draw(L)
for k in range(-8,9):
    x=k*64
    d.line([(x,0),(x+512,512)],fill=(100,62,28),width=3); d.line([(x+512,0),(x,512)],fill=(100,62,28),width=3)
    for t in range(0,512,10):
        d.point((x+t+2,t),fill=(200,160,110)); d.point((x+512-t+2,t),fill=(200,160,110))
L=L.filter(ImageFilter.GaussianBlur(0.7)); L.save(out+'leer.jpg',quality=85)
# --- donker rustiek hout 512
H=512; a=np.zeros((H,H,3),np.float32); yy,xx=np.mgrid[0:H,0:H].astype(np.float32)
g=np.sin(yy*0.35+np.sin(xx*0.004)*3+np.sin(xx*0.03+yy*0.02)*0.6)*0.5+0.5
a[:]=np.array([74,53,37]); a*= (0.85+0.3*g)[...,None]
a+=np.random.default_rng(5).normal(0,4,(H,H,1))
Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(out+'hout.jpg',quality=85)
# --- posters: echte salonfoto's in zwart-wit
for i,(src,box) in enumerate([('galerij-1.jpg',None),('galerij-4.jpg',None),('galerij-7.jpg',None)]):
    im=Image.open('/home/user/totalbeauty/'+src).convert('L')
    w,h=im.size; t=min(w,h*0.7); im=im.crop((int((w-t)/2),0,int((w+t)/2),int(t/0.7)))
    im=ImageOps.autocontrast(im,cutoff=1); im=ImageEnhance.Contrast(im).enhance(1.15)
    im=im.resize((420,600)); im.convert('RGB').save(out+f'poster{i+1}.jpg',quality=82)
print('ok')
