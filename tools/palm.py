"""draws a palm tree into the last field of the tree picture (own work) - colour + normals"""
import numpy as np,math,sys
from PIL import Image,ImageDraw,ImageFilter
R=np.random.default_rng(11); C=512; K=4; N=C*K
T='/home/user/skybound/assets/textures/'; col=Image.open(T+'trees.webp').convert('RGBA'); nor=Image.open(T+'trees_n.webp'); print(nor.size,nor.mode,np.asarray(nor.convert('RGB'))[600:900,1200:1400].reshape(-1,3).mean(0)); nor=nor.convert('RGB')
im=Image.new('RGBA',(N,N),(52,66,30,0)); nm=Image.new('RGB',(N,N),(128,128,255)); d=ImageDraw.Draw(im); dn=ImageDraw.Draw(nm)
cx=N*.5; top=N*.30; H=N
def nrm(x,y,z): l=math.sqrt(x*x+y*y+z*z) or 1; return tuple(int(128+127*v/l) for v in(x,y,z))
def fr(a,L,dr,z,sh):   # one leaf: a angle, L length, dr droop, z towards us, sh brightness
    pts=[]; x,y=tx,top; an=a; n=60
    for i in range(n+1):
        pts.append((x,y,an)); an+= (dr/n)*(1 if math.cos(a)>=0 else -1)*(.4+1.2*i/n); x+=math.cos(an)*L/n*z; y+=math.sin(an)*L/n
    base=np.array([66,92,34])*sh
    for i in range(3,n):
        x,y,an=pts[i]; f=i/n; w=L*.30*math.sin(min(1,f*1.7+.12)*math.pi*.5)*(1-f**4)*(1-.25*f)
        for s in(-1,1):
            q=an+s*(1.05-.55*f)+R.normal(0,.09); g=.42*(1 if s else 0); ex=x+math.cos(q)*w*z**.5; ey=y+math.sin(q)*w+w*g*.5; c=np.clip(base*(.8+.35*R.random())*(1.12-.25*(s*math.sin(an)>0)),0,255).astype(int)
            t=N*.0023; px,py=-math.sin(q)*t,math.cos(q)*t; P=[(x+px,y+py),(x-px,y-py),(ex,ey)]; d.polygon(P,fill=(*c,255)); dn.polygon(P,fill=nrm((ex-tx)/L*.7,(top-ey)/L*.7+.45,.55))
    for (x0,y0,_),(x1,y1,_) in zip(pts,pts[1:]): d.line([(x0,y0),(x1,y1)],fill=(104,112,52,255),width=int(N*.0035))
tx=cx+N*.012
# trunk, slightly bent
for i in range(700):
    f=i/699; y=top+(H-top)*f; x=tx+(cx-tx)*f+math.sin(f*3.1)*N*.008; w=N*(.0085+.006*f**3); b=.82+.3*((i//9)%2)+R.normal(0,.03)
    for s in np.linspace(-1,1,13): k=b*(1.02-.35*abs(s)-.12*s); d.rectangle([x+s*w-1,y,x+(s+.16)*w,y+4],fill=(int(118*k),int(100*k),int(78*k),255)); dn.rectangle([x+s*w-1,y,x+(s+.16)*w,y+4],fill=nrm(s,0,max(.1,1-abs(s))))
for a in np.linspace(.35,2.8,13): fr(a+R.normal(0,.05),N*.20,.5,.62,.55)        # old hanging leaves
L=[(-math.pi*.5+t+R.normal(0,.05)) for t in np.linspace(-1.95,1.95,21)]; R.shuffle(L)
for i,a in enumerate(L): fr(a,N*(.275+.03*R.random()),1.05+.5*R.random(),.62+.38*R.random(),.72+.33*i/len(L))
im=im.resize((C,C),Image.LANCZOS); nm=nm.resize((C,C),Image.LANCZOS); a=np.asarray(im).astype('f4').copy(); al=a[...,3]/255; bl=np.asarray(im.filter(ImageFilter.GaussianBlur(3))).astype('f4'); m=al<.02; a[m,:3]=bl[m,:3]; a[...,3]=np.clip(a[...,3]*1.25,0,255)
o=np.asarray(col).copy(); o[C:,7*C:]=a.astype('u1'); Image.fromarray(o).save(T+'trees.webp',quality=90,method=5,exact=True); q=np.asarray(nor).copy(); s=nor.size[0]//8; q[s:2*s,7*s:]=np.asarray(nm.resize((s,s))); Image.fromarray(q).save(T+'trees_n.webp',quality=90,method=5)
bg=Image.new('RGB',(1024,512),(120,150,190)); bg.paste(col.crop((6*C,C,7*C,2*C)).convert('RGB'),(0,0),col.crop((6*C,C,7*C,2*C)).split()[3]); t=Image.fromarray(a.astype('u1')); bg.paste(t.convert('RGB'),(512,0),t.split()[3]); bg.save(sys.argv[1])
