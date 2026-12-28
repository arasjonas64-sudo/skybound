"""Ground detail sheets, 1024 px each, stacked: grass (4 m), meadow (40 m), soil (6 m), town surface (8 m), woods, town and fields from the air.
R = brightness (128 = unchanged), G,B = slope, A stored apart (hue). Aerial patterns: FlightGear base data, Textures/Terrain (GPL v2). Grass is drawn blade by blade here."""
import sys,os,numpy as np,cv2
from PIL import Image
from scipy.ndimage import gaussian_filter
D=sys.argv[1]; O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets/textures/'); N=1024; out=[]
def lin(im): return (np.asarray(im.convert('RGB')).astype('f4')/255)**2.2
def add(lum,h,hue,k,flat=40):
    l=lum/np.maximum(gaussian_filter(lum,flat*4,mode='wrap'),1e-3); l=np.clip(l/l.mean(),0,2)
    gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0); s=max(np.percentile(np.hypot(gx,gy),97),1e-6)
    out.append(np.stack([np.clip(l**.5*128*1.0,0,255) if 0 else np.clip(l*110,0,255),np.clip(128-gx/s*k*127,0,255),np.clip(128-gy/s*k*127,0,255),np.clip(hue*255,0,255)],2).astype('uint8'))
# blades: drawn from the ground up, each wraps round the edge
r=np.random.default_rng(8); lum=np.full((N,N),.10,'f4'); hgt=np.zeros((N,N),'f4'); hue=np.full((N,N),.35,'f4'); M=64; big=lambda a:cv2.copyMakeBorder(a,M,M,M,M,cv2.BORDER_CONSTANT,value=0)
tuft=gaussian_filter(r.standard_normal((N,N)),22,mode='wrap'); tuft/=tuft.std(); lean=gaussian_filter(r.standard_normal((2,N,N)),(0,50,50),mode='wrap'); lean/=lean.std()
def draw(img,pts,w,v):
    a,b=pts.min(0),pts.max(0)
    for ox in([0]+[N]*int(a[0]<4)+[-N]*int(b[0]>N-4)):
        for oy in([0]+[N]*int(a[1]<4)+[-N]*int(b[1]>N-4)):
            p=pts+(ox,oy); cv2.polylines(img,[np.round(p*16).astype('i4')],False,v,w,cv2.LINE_AA,4)
for z in np.linspace(0,1,52000):
    x,y=r.random(2)*N; ix,iy=int(x),int(y); t=tuft[iy,ix]
    if r.random()>.86+.12*t: continue
    a=np.arctan2(lean[1,iy,ix],lean[0,iy,ix])+r.normal(0,1.0); l=r.uniform(26,66)*(.8+.2*z)*(1+.18*t); b=r.normal(0,.42); q=np.array([[x+np.cos(a+b*k/4)*l*k/4,y+np.sin(a+b*k/4)*l*k/4] for k in range(5)]); dry=r.random()<.13; base=(.24+.34*z)*r.uniform(.78,1.22)*(1.22 if dry else 1); hu=(.92 if dry else np.clip(r.normal(.34,.13),0,.75)); w=1 if r.random()<.72 else 2
    for s in range(4): draw(lum,q[s:s+2],w,float(base*(.62+.15*s))); draw(hgt,q[s:s+2],w,float(z+.06*s)); draw(hue,q[s:s+2],w,float(hu))
add(gaussian_filter(lum,.45,mode='wrap'),gaussian_filter(hgt,.7,mode='wrap'),hue,.75)
g=lin(Image.open(f'{D}/Terrain/airport-grass-summer.png')); l=g@[.3,.59,.11]; add(l,gaussian_filter(l,.8),np.clip((g[...,0]/np.maximum(g[...,1],1e-3)-.35)*1.1,0,1),.5)
g=lin(Image.open(f'{D}/Terrain/gravel_gray.png').convert('RGB').resize((N,N),Image.LANCZOS)); l=g@[.3,.59,.11]; add(l,gaussian_filter(l,1),np.full((N,N),.5),.8)
a=r.standard_normal((N,N)); l=1+.10*a+.16*(lambda q:q/q.std())(gaussian_filter(a,2,mode='wrap'))+.10*(lambda q:q/q.std())(gaussian_filter(r.standard_normal((N,N)),30,mode='wrap')); add(np.clip(l,.2,2).astype('f4'),gaussian_filter(l,1),np.full((N,N),.5),.35)
for f,k in(('deciduous-hires',.9),('town-europe',.55),('cropgrass-hires',.35)):
    g=lin(Image.open(f'{D}/Terrain/{f}.png').convert('RGB').resize((N,N),Image.LANCZOS)); l=g@[.3,.59,.11]; add(np.clip(l,0,np.percentile(l,99.7)),gaussian_filter(l,.8),np.clip((g[...,0]/np.maximum(g[...,1],1e-3)-.35)*.9,0,1),k)
A=np.concatenate(out); Image.fromarray(A[...,0]).save(O+'ground_l.webp',quality=90,method=5); Image.fromarray(np.stack([A[...,1],A[...,3],A[...,2]],2)).save(O+'ground_n.webp',quality=92,method=5,use_sharp_yuv=True)
print(A.shape,[os.path.getsize(O+f)//1024 for f in('ground_l.webp','ground_n.webp')],'KB')
