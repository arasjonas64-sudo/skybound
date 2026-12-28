"""Sharper paint for the player's aircraft (shapes stay as they are). usage: python3 -I enhance_paint.py paint ID... | normals ID... | maps
paint: outside pictures at the full size of the original, small ones doubled with crisp edges; maps: the panel and rivet maps of the models; normals: exact surface directions"""
import os,sys,json,glob,re
import numpy as np
from PIL import Image
from scipy import ndimage as nd
Image.MAX_IMAGE_PIXELS=None
D='/tmp/claude-0/s/625749074627/scratchpad/dl/'; A='/home/user/skybound/assets/aircraft/'
SRC=dict(a320='A320-family',b738='737-800',b744='747-400',b788='787-8',b772='777',a388='A380-omega',conc='Concorde',b190='b1900d',dhc6='dhc6',pc12='PC-12',cub='J3Cub',c172='c172p',sr22='Cirrus-SR22',seneca='SenecaII',bravo='Citation-Bravo',f16='f16',spit='Spitfire')
EXT=dict(a320=['SAS_fuselage','SAS_engine'],b738=['737_800'],b744=['KLM'],b788=['BOE','wings'],b772=['paint1'],a388=['F_WWDD'],conc=['concorde'],b190=['ANZ'],dhc6=['paint2_R'],pc12=['texture'],cub=['texture'],c172=['fuselage','wing','tail'],sr22=['texture'],bravo=['Paint1','Paint2'],f16=['f16'],spit=['spitfireV_tx_00','seafire_tx_00_','spitfire_tx_00'],seneca=[])
def white(im):
    if im.mode in('RGBA','LA','P'):
        im=im.convert('RGBA'); b=Image.new('RGBA',im.size,(255,255,255,255)); b.alpha_composite(im); im=b
    return im.convert('RGB')
def crisp(im,k=2,depth=.8):
    """k times bigger: steps are smoothed along the direction of each edge (short ones, then long ones), then the blur of the enlargement is pulled together across it, without halos"""
    import cv2; cv2.setNumThreads(1); a=np.asarray(im.resize((im.width*k,im.height*k),Image.LANCZOS)).astype(np.float32); W=np.float32([.3,.59,.11]); G=lambda x,r:cv2.GaussianBlur(x,(0,0),r); S=lambda x:(cv2.Sobel(x,-1,1,0)/8,cv2.Sobel(x,-1,0,1)/8); Y,X=np.mgrid[0:a.shape[0],0:a.shape[1]].astype(np.float32); at=lambda dx,dy:cv2.remap(a,X+dx,Y+dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    for r,R in((1.5*k,2.4),(3.0*k,4.5)):
        gx,gy=S(G(a@W,1.0)); xx=G(gx*gx,r); yy=G(gy*gy,r); xy=G(gx*gy,r); q=np.sqrt((xx-yy)**2+4*xy*xy); co=(q/(xx+yy+.02))**2; th=.5*np.arctan2(2*xy,xx-yy)+np.pi/2; w=np.where((xx+yy>.05)&(co>.15),co,0).astype(np.float32)[...,None]; c=np.cos(th).astype(np.float32); s=np.sin(th).astype(np.float32); acc=a.copy(); n=1.0
        for d in range(1,int(1.9*R*k)+1,1 if R<3 else 2):
            g=float(np.exp(-(d/(R*k))**2))
            for e in(-d,d): acc+=g*at(c*e,s*e); n+=g
        a=a*(1-w)+acc/n*w
    gx,gy=S(G(a@W,.7)); e=G(np.minimum(np.hypot(gx,gy)*6,255),1.1); dx,dy=S(e); h=np.hypot(dx,dy); f=np.where(h>.4,np.minimum(h*.16,depth)/np.maximum(h,.4),0).astype(np.float32); a=at(-dx*f,-dy*f); return Image.fromarray(np.clip(a,0,255).astype('uint8'))
def best(im,top=4096):
    if max(im.size)>top: f=top/max(im.size); return im.resize((round(im.width*f),round(im.height*f)),Image.LANCZOS)
    if max(im.size)<=2052: k=2 if max(im.size)>1100 else 3; return crisp(im,k)
    return im
def out(im,p): im.save(p,quality=88,method=4)
def paint(a):
    idx={}
    for p in glob.glob(D+SRC[a]+'/**/*',recursive=True):
        b,e=os.path.splitext(os.path.basename(p))
        if e.lower() in('.png','.jpg','.rgb','.jpeg'): idx.setdefault(re.sub(r'\W','_',b).lower(),[]).append(p)
    for t in EXT[a]:
        f=A+a+'/tex/'+t+'.webp'; cur=Image.open(f)
        if cur.mode!='RGB': print(a,t,'keeps',cur.mode,cur.size); continue
        small=np.asarray(cur.resize((64,64),Image.BOX)).astype(float); pick=None
        for p in idx.get(re.sub(r'\W','_',t).lower(),[]):
            try: im=white(Image.open(p))
            except Exception: continue
            d=np.abs(np.asarray(im.resize((64,64),Image.BOX)).astype(float)-small).mean()
            if d<4 and (pick is None or im.width>pick.width): pick=im
        src='source' if pick else 'game file'; old=os.environ.get('OLD','')+'/'+a+'/tex/'+t+'.webp'; im=best(pick or Image.open(old if os.path.exists(old) else f).convert('RGB')); out(im,f); print(a,t,cur.size,'>',im.size,src,flush=True)
    s=open('/home/user/skybound/tools/build_liveries.py').read(); i=s.index("L={"); ns={'N':'CFM-NEO/2k/CFM-LEAP-white.png'}; exec(s[i:s.index('def white')],ns)
    if a in ns['L']:
        d,mx,tex,base,li=ns['L'][a]
        for q in li:
            im=best(white(Image.open(D+d+q[2]))); out(im,A+a+'/liv/'+q[0]+'.webp')
        print(a,len(li),'airlines',im.size,flush=True)
def maps():
    M=[('a320','SAS_fuselage','A320-family/Models/Effects/Lightmaps/Fuse-Main-Normal.png',4096),('a320','SAS_engine','A320-family/Models/Effects/Lightmaps/Engine-LEAPA1-Normal.png',2048),('b744','KLM','747-400/Models/Effects/normalmap.png',4096),('b190','ANZ','b1900d/Models/Effects/normalmap.png',4096),('c172','fuselage','c172p/Models/fuselage-normal.png',4096),('c172','wing','c172p/Models/wing-normal.png',4096),('c172','tail','c172p/Models/tail-normal.png',4096)]
    for a,t,p,mx in M:
        os.makedirs(A+a+'/nrm',exist_ok=True); im=Image.open(D+p).convert('RGB'); v=np.asarray(im).astype(float); print(a,t,im.size,'strength',np.abs(v[...,:2]-127.5).mean().round(2),'top',np.percentile(np.abs(v[...,:2]-127.5),99.5)); im.save(A+a+'/nrm/'+t+'.webp',quality=90,method=4)
def normals(a):
    """the stored directions have 1/127 steps, which shows in reflections: measure them again on the unchanged shape, inside the same smooth areas"""
    f=A+a+'/model.json'; J=json.load(open(f)); B=bytearray(open(A+a+'/model.bin','rb').read()); base=J.get('n16') or len(B); B=B[:base]; Vs=[];Ns=[];Fs=[];o=0
    for g in J['groups']:
        n=g['v']; Vs.append(np.frombuffer(B,np.float32,n*3,g['P']).reshape(-1,3)); Ns.append(np.frombuffer(B,np.int8,n*4,g['N']).reshape(-1,4)[:,:3].astype(np.float32)); Fs.append(np.frombuffer(B,np.uint32 if g['u32'] else np.uint16,g['i'],g['I']).astype(np.int64).reshape(-1,3)+o); o+=n
    V=np.concatenate(Vs); N=np.concatenate(Ns); F=np.concatenate(Fs); L=np.linalg.norm(N,axis=1,keepdims=True); N0=N/np.maximum(L,1e-6)
    key=np.concatenate([np.round(V*2e4).astype(np.int64),N.astype(np.int64)],1); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); G=inv.max()+1; acc=np.zeros((G,3))
    p=V[F].astype(np.float64); fn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); fl=np.linalg.norm(fn,axis=1); fu=fn/np.maximum(fl,1e-18)[:,None]; an=[]
    for k in range(3):
        u=p[:,(k+1)%3]-p[:,k]; w=p[:,(k+2)%3]-p[:,k]; an.append(np.arccos(np.clip((u*w).sum(1)/np.maximum(np.linalg.norm(u,axis=1)*np.linalg.norm(w,axis=1),1e-18),-1,1)))
    res=[]
    for way in ('angle','area','angle*area','even'):
        acc=np.zeros((G,3))
        for k in range(3): np.add.at(acc,inv[F[:,k]],fu*dict(zip(('angle','area','angle*area','even'),(an[k],fl,an[k]*fl,np.where(fl>1e-12,1,0))))[way][:,None])
        R=acc[inv]; R/=np.maximum(np.linalg.norm(R,axis=1,keepdims=True),1e-12); sg=np.sign((R*N0).sum(1,keepdims=True)); R*=np.where(sg==0,1,sg); c=(R*N0).sum(1); res.append(((c>np.cos(np.radians(.6))).mean(),way,R,c))
    good,way,R,c=max(res,key=lambda q:q[0]); lim=np.radians(.45); ang=np.arccos(np.clip(c,-1,1)); t=np.minimum(1,lim/np.maximum(ang,1e-6)); t=np.where(ang>np.radians(12),0,t)[:,None]; use=N0*(1-t)+R*t; use/=np.maximum(np.linalg.norm(use,axis=1,keepdims=True),1e-9); ok=c>np.cos(np.radians(.6)); print(way,end=' ')
    q=np.zeros((len(V),4),np.int16); q[:,:3]=np.round(use*32767); B+=b'\0'*((-len(B))%4); J['n16']=len(B); k=0
    for g in J['groups']: g['Q']=J['n16']+k*8; k+=g['v']
    open(A+a+'/model.bin','wb').write(bytes(B)+q.tobytes()); json.dump(J,open(f,'w'),separators=(',',':')); print(a,len(V),'exact',round(ok.mean()*100),'%',flush=True)
if __name__=='__main__':
    w=sys.argv[1]
    if w=='maps': maps()
    for a in sys.argv[2:]: globals()[w](a)
