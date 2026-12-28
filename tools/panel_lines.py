"""Panel and rivet relief for aircraft whose models came without one: thin dark lines in the paint become shallow grooves. The shapes stay as they are.
usage: python3 -I panel_lines.py ID..."""
import os,sys,glob
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS=None; cv2.setNumThreads(1); A='/home/user/skybound/assets/aircraft/'
T=dict(b738=['737_800'],b788=['wings','BOE'],a388=['F_WWDD'],conc=['concorde'],dhc6=['paint2_R'],pc12=['texture'],cub=['texture'],sr22=['texture'],bravo=['Paint1','Paint2'],f16=['f16'],spit=['spitfireV_tx_00','seafire_tx_00_','spitfire_tx_00'],b772=['paint1'])
L=dict(b738=['737_800'],b788=['BOE'],a388=['F_WWDD'],b772=['paint1'])   # paint that every airline replaces
def lines(f,size=None):
    im=Image.open(f).convert('L'); im=im if not size or im.size==size else im.resize(size,Image.LANCZOS); im=np.asarray(im).astype(np.float32); k=max(1,round(im.shape[1]/2048)); w=2*(2*k)+3
    bh=cv2.morphologyEx(im,cv2.MORPH_BLACKHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(w,w))); wh=cv2.morphologyEx(im,cv2.MORPH_TOPHAT,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(w,w)))
    h=-np.clip(bh-3,0,26)/26-np.clip(wh-10,0,16)/16*.25; return h.astype(np.float16),k
def groove(f,o,mx=4096,liv=()):
    h,k=lines(f); size=h.shape[::-1]
    if liv: h=np.sort(np.stack([h]+[lines(q,size)[0] for q in liv]),0)[int(len(liv)*.55)]   # only what most airlines share: seams and rivets, not one airline's letters
    h=cv2.GaussianBlur(h.astype(np.float32),(0,0),.8*k)
    # faint waviness of thin sheet between the frames, as on real skin
    r=np.random.default_rng(3); n=cv2.resize(r.standard_normal((h.shape[0]//(26*k),h.shape[1]//(26*k))).astype(np.float32),h.shape[::-1],interpolation=cv2.INTER_CUBIC); h=h+n*.05
    gx=cv2.Sobel(h,-1,1,0)/8*k; gy=cv2.Sobel(h,-1,0,1)/8*k; s=2.2; n=np.stack([-gx*s,gy*s,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    q=Image.fromarray(np.clip(n*127.5+127.5,0,255).round().astype('uint8')); q=q if max(q.size)<=mx else q.resize((mx,mx*q.height//q.width),Image.LANCZOS); q.save(o,quality=86,method=4); print(o.split('aircraft/')[1],q.size,os.path.getsize(o)//1024,'KB','lines',float((h<-.3).mean().round(4)),flush=True)
for a in sys.argv[1:]:
    os.makedirs(A+a+'/nrm',exist_ok=True)
    for t in T[a]: groove(A+a+'/tex/'+t+'.webp',A+a+'/nrm/'+t+'.webp',liv=sorted(glob.glob(A+a+'/liv/*.webp'))[:9] if t in L.get(a,()) else ())
