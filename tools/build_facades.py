"""Building fronts and roofs: two picture sheets, 1024x512 per layer (16 bays x 8 floors of 3.2 m, ground floor at the bottom).
Photos of fronts: FlightGear base data, Textures/Buildings (GPL v2). Terminals, halls, roofs: drawn here.
usage: build_facades.py DIR_WITH_FLIGHTGEAR_TEXTURES"""
import sys,numpy as np,json,os
from PIL import Image
from scipy.ndimage import gaussian_filter,zoom
Image.MAX_IMAGE_PIXELS=None
D=sys.argv[1]; O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets/textures/')
W,H=1024,512; rng=np.random.default_rng(4); L=[]; NAMES=[]
def noise(s,seed=0,w=W,h=H):   # seamless soft noise, sigma s
    a=np.random.default_rng(seed).standard_normal((h,w)).astype('f4'); a=gaussian_filter(a,s,mode='wrap'); return a/a.std()
def add(name,col,glass,lit,hgt):
    lum=col.mean(2); fine=lum-gaussian_filter(lum,3); hh=hgt*(1-gaussian_filter(glass,.7)*.0)+fine*(.08 if name[:2]=='r_' else .35)*(1-glass)
    gx=(np.roll(hh,-1,1)-np.roll(hh,1,1)); gy=(np.roll(hh,-1,0)-np.roll(hh,1,0)); k=2.2
    n=np.stack([-gx*k,gy*k,np.ones_like(gx)],2); n/=np.linalg.norm(n,axis=2,keepdims=True)
    b=np.where(glass>.02,glass*85+lit*170*(glass>.4),0)
    L.append((np.clip(col*255,0,255).astype('uint8'),np.stack([n[...,0]*127+128,n[...,1]*127+128,np.clip(b,0,255)],2).astype('uint8'))); NAMES.append(name)
S={}
def sheet(a):
    if a not in S: S[a]=[np.asarray(Image.open(f'{D}/Buildings/{a}{k}.png').convert('RGB')).astype('f4')/255 for k in('','-orm','-emissive')]
    return S[a]
def photo(name,a,x,y,w,rows,ground=None,tone=1.,sat=1.):
    c,m,e=sheet(a); h=rows*64; q=[z[y:y+h,x:x+w] for z in(c,m,e)]
    if w<W: q=[np.concatenate([z]*(W//w),1) for z in q]
    if ground: q=[np.concatenate([z[:-64],g[ground[1]:ground[1]+64,ground[0]:ground[0]+W]]) for z,g in zip(q,sheet(ground[2]))]
    if rows==3: q=[np.concatenate([z[0:64],z[64:128]]*3+[z[64:128]]*0+[z[64:128],z[128:192]]) for z in q]   # upper floors in turn above the ground floor
    c,m,e=q; g=np.clip(1-m[...,1]*1.0,0,1); g=(g>.4).astype('f4'); lu=c.mean(2,keepdims=True); c=np.clip((lu+(c-lu)*sat)*tone,0,1)
    el=e.max(2); lit=np.clip((el-.42)/.4,0,1)*g
    if lit.sum()<.3*g.sum(): r=np.random.default_rng(len(L)).random((H//64,W//64)); cell=np.repeat(np.repeat((r<.42)*(.45+r),64,0),64,1); lit=np.maximum(lit,np.clip(cell*g*(.75+c.mean(2)),0,1).astype('f4'))
    hg=-gaussian_filter(g,.8)*.5; add(name,c,g,lit,hg)
N,G,T='northern-europe','global','southern-europe'
photo('n_rib',N,0,1408,1024,8); photo('n_blue',N,1024,1408,1024,8,sat=.7); photo('n_white',N,0,1920,1024,8); photo('n_hotel',N,1024,1920,1024,8); photo('n_slab',N,0,2432,1024,8,sat=.7); photo('n_beige',N,1024,2432,1024,8)
photo('n_tred',N,0,896,512,8); photo('n_torange',N,512,896,512,8); photo('n_tgrey',N,1024,896,1024,8)
for k in range(6):
    for s in(0,1): photo(f'nh{k}{"lr"[s]}',N,s*1024,2944+192*k,1024,3)
photo('g_office',G,0,1408,1024,8); photo('g_balc',G,1024,1920,1024,8); photo('g_mix',G,0,1920,1024,8,sat=.75); photo('g_deco',G,0,2432,1024,8); photo('g_sixties',G,1024,2432,1024,8,ground=(0,2432+448,G)); photo('g_tower',G,0,832,512,8); photo('g_teal',G,512,600,1024,8,sat=.55)
for k in range(6):
    for s in(0,1): photo(f'gh{k}{"lr"[s]}',G,s*1024,2944+192*k,1024,3)
photo('s_white',T,0,1408,1024,8); photo('s_balc',T,0,1920,1024,8); photo('s_deco',T,0,2432,1024,8)
for k in range(6):
    for s in(0,1):
        if (k,s)not in((3,1),(4,1),(5,1)): photo(f'sh{k}{"lr"[s]}',T,s*1024,2944+192*k,1024,3)
# ---- drawn fronts
yy,xx=np.mgrid[0:H,0:W].astype('f4'); up=(H-1-yy)/64.   # up: floors above ground
def bar(v,p,w): t=np.abs((v/p+.5)%1-.5)*p; return np.clip(w/2-t+.5,0,1)      # line every p pixels, w wide
def glasscol(seed,base,cell):   # panes with slightly different sky and blinds
    a,b=cell; r=np.random.default_rng(seed); ch,cw=int(np.ceil(H/b)),int(W//a); q=r.random((ch,cw)); q=np.repeat(np.repeat(q,int(b),0),int(a),1)[:H,:W]; c=np.array(base,'f4')[None,None]*(.72+.5*q[...,None]); c=c*(1+noise(18,seed)[...,None]*.08); return c,q
def curtain(name,seed,base,frame,cell,fw,floorband,rowcol):
    c,q=glasscol(seed,base,cell); f=np.maximum(bar(xx,cell[0],fw),bar(yy,cell[1],fw)); fl=bar(yy,64,floorband); c=c*(1-fl[...,None])+np.array(rowcol,'f4')*fl[...,None]; c=c*(1-f[...,None])+np.array(frame,'f4')*f[...,None]
    g=(1-np.maximum(f,fl*.8)); r=np.random.default_rng(seed+9).random((8,W//int(cell[0]*2))); lit=np.repeat(np.repeat(r,64,0),int(cell[0]*2),1)[:H,:W]; add(name,c,(g>.5).astype('f4'),np.clip((lit-.35)*1.2,0,1)*(.55+.45*q),f*.6+fl*.3)
curtain('terminal',21,(.20,.27,.31),(.70,.72,.74),(32,32),3,7,(.62,.64,.66)); curtain('glass',22,(.21,.31,.38),(.44,.49,.53),(16,64),1.6,12,(.30,.37,.42)); curtain('glass2',23,(.22,.27,.29),(.62,.63,.63),(32,64),4,18,(.60,.60,.58))
def ribs(p,a): return a*np.sin(xx/p*2*np.pi)
stain=lambda s:np.clip(gaussian_filter(np.random.default_rng(s).random((H,W)).astype('f4'),(40,1.2),mode='wrap')-.5,-1,1)*3
def metal(name,seed,base,p,joints=True,glassband=None,doors=None,dock=False):
    h=ribs(p,.35); c=np.array(base,'f4')*(1+.07*np.sin(xx/p*2*np.pi+1.1)+stain(seed)*.35+noise(60,seed)*.02)[...,None]; g=np.zeros((H,W),'f4'); lit=g.copy()
    if joints: j=bar(yy,128,2); c*=(1-j*.35)[...,None]
    c*=np.clip(.72+.5*up,0,1)[...,None]
    if glassband:
        lo,hi=glassband; m=((up>lo)&(up<hi)).astype('f4'); fr=np.maximum(bar(xx,32,2.5),np.clip(1-np.minimum(np.abs(up-lo),np.abs(up-hi))*20,0,1)); gc,q=glasscol(seed+3,(.24,.31,.35),(32,16)); mm=m*(1-fr); c=c*(1-m[...,None])+(gc*(1-fr[...,None])+.72*fr[...,None])*m[...,None]; g=np.maximum(g,mm); lit=np.maximum(lit,mm*(q>.4)*.7); h=h*(1-m)
    for x0,w,hf,col in doors or []:
        m=((xx>=x0)&(xx<x0+w)&(up<hf)).astype('f4'); e=m*(1-((xx>=x0+3)&(xx<x0+w-3)&(up<hf-.05)).astype('f4')); pan=bar(yy,11 if w<130 else 32,1.5)*.25+(bar(xx-x0,w/4,2.5)*.4 if w>=130 else 0); dc=np.array(col,'f4')*(1-pan[...,None]); c=c*(1-m[...,None])+dc*m[...,None]; c=c*(1-e[...,None])+.12*e[...,None]; h=h*(1-m)-m*.6
        if dock: b=((xx>=x0-3)&(xx<x0+w+3)&(up<.35)).astype('f4'); c=c*(1-b[...,None])+.07*b[...,None]
    add(name,c,(g>.5).astype('f4'),lit,h)
metal('hangar',31,(.74,.77,.80),10,glassband=(4.2,4.7),doors=[(24,464,4.0,(.60,.64,.68)),(536,464,4.0,(.60,.64,.68))]); metal('sheet',32,(.72,.73,.73),8,doors=[(200,26,.72,(.32,.36,.40)),(720,26,.72,(.32,.36,.40))]); metal('dock',33,(.70,.71,.72),12,glassband=(2.45,2.85),doors=[(k*102+30,58,1.15,(.86,.86,.84)) for k in range(10)],dock=True); metal('works',34,(.62,.60,.56),256,glassband=(1.2,2.0),doors=[(96,90,1.3,(.30,.38,.46)),(608,90,1.3,(.42,.30,.26))])
curtain('green',35,(.42,.50,.48),(.80,.82,.82),(16,32),1.6,0,(.8,.8,.8))
b=((up%1)>.42).astype('f4'); pil=bar(xx,128,12); dark=b*(1-pil); c=np.array((.60,.59,.56),'f4')*(1+noise(2,41)*.03+stain(42)*.4)[...,None]; c=c*(1-dark[...,None])+np.array((.045,.047,.05),'f4')*dark[...,None]; add('parking',c,np.zeros((H,W),'f4'),dark*0,-dark*.7)
c=np.array((.70,.70,.69),'f4')*(1+noise(2.5,43)*.02+stain(44)*.35)[...,None]*(1-np.maximum(bar(xx,96,1.6),bar(yy,64,1.6))*.3)[...,None]; add('plain',c,np.zeros((H,W),'f4'),np.zeros((H,W),'f4'),-np.maximum(bar(xx,96,2),bar(yy,64,2))*.3)
# ---- roofs: 12.8 m x 6.4 m, 80 px/m
def tiles(name,seed,base,pw,ph,round_,var):
    r=np.random.default_rng(seed); nr,nc=H//ph,W//pw; q=r.random((nr,nc)); off=(np.arange(H)//ph%2*(0 if round_ else pw//2))[:,None]; ci=((xx.astype(int)+off)//pw)%nc; ri=(yy.astype(int)//ph)%nr; v=q[ri,ci]; fx=((xx+off)%pw)/pw; fy=(yy%ph)/ph
    pro=(np.sin(fx*2*np.pi)*.5+.5) if round_ else 1-np.clip(1-np.minimum(fx,1-fx)*pw/1.2,0,1)*.8; h=(pro*.7 if round_ else pro*.25)+fy*.5; sh=(.62+.38*np.clip(fy*5,0,1))*(.80+.25*pro if round_ else .72+.28*pro)
    old=np.clip(noise(26,seed)*.5+.1,0,1)*.28+np.clip(noise(7,seed+1)*.6-.4,0,1)*.15; hue=np.array(base,'f4')*(1+(v-.5)[...,None]*var*np.array([1,.85,.75])); c=hue*sh[...,None]*(1-old[...,None])+np.array((.30,.31,.27),'f4')*old[...,None]; add(name,c,np.zeros((H,W),'f4'),np.zeros((H,W),'f4'),h)
tiles('r_red',51,(.47,.29,.23),16,32,True,.3); tiles('r_orange',52,(.56,.40,.31),16,32,True,.35); tiles('r_brown',53,(.40,.28,.23),32,32,False,.4); tiles('r_slate',54,(.30,.32,.35),32,16,False,.4); tiles('r_grey',55,(.42,.42,.42),32,32,False,.35)
Z=np.zeros((H,W),'f4')
seam=bar(xx,32,3); c=np.array((.50,.53,.55),'f4')*(1+noise(40,61)*.04+stain(62)*.25-seam*.25+np.roll(seam,2,1)*.2)[...,None]; add('r_metal',c,Z,Z,seam)
g=rng.random((H,W)).astype('f4'); g=gaussian_filter(g,.8,mode='wrap'); g=(g-g.mean())/g.std(); c=np.array((.50,.49,.46),'f4')*(1+g*.11+noise(100,63)*.02+noise(9,64)*.02)[...,None]; add('r_gravel',c,Z,Z,g*.15)
j=np.maximum(bar(xx,80,2),bar(yy,512,2)); c=np.array((.30,.30,.31),'f4')*(1+noise(80,65)*.025+noise(2,66)*.03-j*.35)[...,None]; pud=np.clip(noise(60,67)-1.1,0,1); c=c*(1-pud[...,None]*.12); add('r_felt',c,Z,Z,j*.2)
j=np.maximum(bar(xx,160,1.6),bar(yy,256,1.6)); c=np.array((.74,.74,.72),'f4')*(1+noise(110,68)*.015-j*.15+stain(69)*.1)[...,None]; add('r_light',c,Z,Z,j*.15)
sk=((xx%256>96)&(xx%256<160)&(yy%256>40)&(yy%256<216)).astype('f4'); f=np.clip(sk-(((xx%256>100)&(xx%256<156)&(yy%256>44)&(yy%256<212)).astype('f4')),0,1); c=np.array((.55,.57,.58),'f4')*(1+.05*np.sin(xx/8*2*np.pi)+noise(40,70)*.015)[...,None]; c=c*(1-sk[...,None])+np.array((.46,.56,.60),'f4')*sk[...,None]; c=c*(1-f[...,None])+.8*f[...,None]; add('r_hall',c,(sk-f>.5).astype('f4'),Z,sk*.8+.1*np.sin(xx/8*2*np.pi))
n=len(L); C=4; R=-(-n//C)
for i,(f,q) in enumerate((('front',86),('front_n',90))):
    im=np.zeros((R*H,C*W,3),'uint8')
    for k,l in enumerate(L): im[k//C*H:k//C*H+H,k%C*W:k%C*W+W]=l[i]
    Image.fromarray(im).save(O+f'{f}.webp',quality=q,method=4,use_sharp_yuv=True)
json.dump(dict(cols=C,names=NAMES),open(O+'front.json','w')); print(n,'layers',[os.path.getsize(O+f)//1024 for f in('front.webp','front_n.webp')],'KB')
