"""All the small houses around an airport as light boxes with a roof: 8 bytes each. usage: build_houses.py ICAO...   (after build_near.py and build_city.py)
file: 'HSE1', u32 cells of 2 km; per cell i16 cx, i16 cz, u32 n, then n x (u16 x*30, u16 z*30, u8 long side*4, u8 short side*4, u8 angle of 180/256 deg, u8 height*8), largest first"""
import numpy as np,sys,struct,math,pyarrow.parquet as pq,shapely,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from geo import *
O='/home/user/skybound/assets/airports/'; Q=S if 'S' in globals() else sys.exit('no data folder')
DEF=dict(apartments=13,terrace=8,detached=6.5,house=7.5,semidetached_house=7.5,school=9,church=14,commercial=8,retail=7,industrial=8)
SKIP={'shed','garage','garages','carport','roof','greenhouse','allotment_house','houseboat','static_caravan','bridge_structure','service','hut','hangar'}
def existing(f):
    P=[]; b=open(f,'rb').read(); nc=struct.unpack_from('<I',b,4)[0]; o=8
    for _ in range(nc):
        cx,cz,fl=struct.unpack_from('<hhI',b,o); o+=8
        for _ in range(fl&0x3fffffff):
            nv=struct.unpack_from('<H',b,o+4)[0]; a=np.frombuffer(b,'<i2',nv*2,o+10).reshape(-1,2)/10.+[cx*1000,cz*1000]; o+=10+4*nv; P.append((a[:,0].min(),a[:,1].min(),a[:,0].max(),a[:,1].max()) if nv<3 else a)
    return shapely.polygons([shapely.linearrings(np.vstack([a,a[:1]])) for a in P])
def rects(A):
    kx,ky=scale(A); X=[]
    for n in('building','cbuilding'):
        f=S+f'ov/{A}_{n}.parquet'
        if not os.path.exists(f): continue
        for bt in pq.ParquetFile(f).iter_batches(60000,columns=['geometry','class','height','num_floors']):
            g=shapely.transform(shapely.from_wkb(np.array(bt['geometry'].to_pylist(),dtype=object)),lambda c:np.stack([(c[:,0]-AP[A]['lon'])*kx,-(c[:,1]-AP[A]['lat'])*ky],1)); ar=shapely.area(g); c=bt['class'].to_pylist()
            ok=np.nonzero((ar>42)&(ar<2500)&np.array([q not in SKIP for q in c]))[0]
            if not len(ok): continue
            q=shapely.oriented_envelope(g[ok]); q=np.array([z if z.geom_type=='Polygon' else None for z in q],dtype=object); k=np.array([z is not None for z in q]); ok=ok[k]; q=q[k]; C=shapely.get_coordinates(q).reshape(-1,5,2)
            e0=C[:,1]-C[:,0]; e1=C[:,2]-C[:,1]; l0=np.hypot(*e0.T); l1=np.hypot(*e1.T); lg=l0>=l1; L=np.where(lg,l0,l1); W=np.where(lg,l1,l0); e=np.where(lg[:,None],e0,e1); an=np.arctan2(e[:,1],e[:,0])%math.pi; s=np.clip(np.sqrt(ar[ok]/np.maximum(L*W,1)),.75,1); m=C[:,:4].mean(1)
            H=bt['height'].to_pylist(); F=bt['num_floors'].to_pylist(); h=np.array([H[i] or (F[i]*3.0+1.5 if F[i] else DEF.get(c[i]) or (5.5 if ar[i]<80 else 7.2 if ar[i]<260 else 9)) for i in ok]); X.append(np.stack([m[:,0],m[:,1],L*s,W*s,an,h],1))
    X=np.concatenate(X); X=X[(X[:,2]>4)&(X[:,3]>3)&(X[:,2]<63)&(X[:,3]<63)]; X[:,5]=np.clip(X[:,5],3.5,31)
    keep=np.ones(len(X),bool); p=shapely.points(X[:,:2])
    for f in(f'{O}{A}_buildings.bin',f'{O}{A}_city.bin'):
        if os.path.exists(f): t=shapely.STRtree(existing(f)); keep[np.unique(t.query(p,predicate='intersects')[0])]=False
    X=X[keep]; _,u=np.unique(np.round(X[:,:2]/3).astype(int),axis=0,return_index=True); return X[u]   # (the two sources overlap)
for A in sys.argv[1:]:
    X=rects(A); X=X[np.argsort(-X[:,2]*X[:,3],kind='stable')]; c=np.floor(X[:,:2]/2000).astype(int); key=c[:,0]*1000+c[:,1]; out=bytearray(); n=0
    for k in np.unique(key):
        s=np.nonzero(key==k)[0]; cx,cz=c[s[0]]; r=np.zeros(len(s),dtype=[('x','<u2'),('z','<u2'),('w','u1'),('d','u1'),('a','u1'),('h','u1')]); q=X[s]; r['x']=np.clip((q[:,0]-cx*2000)*30,0,65535); r['z']=np.clip((q[:,1]-cz*2000)*30,0,65535); r['w']=q[:,2]*4; r['d']=q[:,3]*4; r['a']=np.minimum(255,q[:,4]/math.pi*256); r['h']=q[:,5]*8; out+=struct.pack('<hhI',cx,cz,len(s))+r.tobytes(); n+=1
    open(f'{O}{A}_houses.bin','wb').write(b'HSE1'+struct.pack('<I',n)+out); print(A,len(X),'houses',n,'cells',len(out)>>10,'KB',flush=True)
