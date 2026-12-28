"""2 m/px composite around the airport, building footprints and tree positions."""
import numpy as np,sys,json,struct,math
import pyarrow.parquet as pq, shapely
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,map_coordinates,distance_transform_edt,zoom
from geo import *
from build_terrain import color
A=sys.argv[1]; P=proj(A); kx,ky=scale(A); HALF=8192.; N=8192; O='/home/user/skybound/assets/'
ap=json.load(open(O+f'airports/{A}.json')); rng=np.random.default_rng(5)
px=lambda x,z:((x+HALF)/(2*HALF)*N,(z+HALF)/(2*HALF)*N)
def load(t,cols): 
    tb=pq.read_table(S+f'ov/{A}_{t}.parquet',columns=['geometry']+cols); return shapely.from_wkb(np.array(tb['geometry'].to_pylist(),dtype=object)),tb.select(cols).to_pydict()
def tolocal(g): return shapely.transform(g,lambda c:np.stack([(c[:,0]-AP[A]['lon'])*kx,-(c[:,1]-AP[A]['lat'])*ky],1))
box=shapely.box(-HALF,-HALF,HALF,HALF)
def polys(g):
    if g.geom_type=='Polygon': return [g]
    return [q for q in getattr(g,'geoms',[]) if q.geom_type=='Polygon']
def mask(shapes,ss=1):
    im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im)
    for g in shapes:
        for p in polys(g):
            d.polygon([px(*c) for c in p.exterior.coords],fill=255)
            for h in p.interiors: d.polygon([px(*c) for c in h.coords],fill=0)
    return im
# ---- satellite base
raw=np.load(S+f'sat/{A}.npy',mmap_mode='r'); H,W=raw.shape[1:]; x0,y0,x1,y1=R[A]; lc=np.load(S+f'sat/{A}_lc.npy')
def win(lat,lon): return (lon-x0)/(x1-x0)*W,(y1-lat)/(y1-y0)*H
c0,r0=win(AP[A]['lat']+HALF/ky,AP[A]['lon']-HALF/kx); c1,r1=win(AP[A]['lat']-HALF/ky,AP[A]['lon']+HALF/kx)
f0,g0,f1,g1=int(c0)-3,int(r0)-3,int(c1)+4,int(r1)+4; sub=np.asarray(raw[:,g0:g1,f0:f1]).astype('f4')
col=color(sub[:3],A); ndvi=(sub[3]-sub[0])/(sub[3]+sub[0]+1); lcs=lc[g0:g1,f0:f1]
yy=(np.linspace(r0,r1,N,endpoint=False)-g0).astype('f4')-.4; xx=(np.linspace(c0,c1,N,endpoint=False)-f0).astype('f4')-.4
def up(a,order=3):
    # separable resample
    from scipy.interpolate import interp1d
    b=zoom_axis(a,yy,0); return zoom_axis(b,xx,1)
def zoom_axis(a,t,ax):
    a=np.moveaxis(a,ax,0); n=a.shape[0]; i=np.clip(np.floor(t).astype(int),1,n-3); f=(t-i).reshape(-1,*[1]*(a.ndim-1)).astype('f4')
    p0,p1,p2,p3=a[i-1],a[i],a[i+1],a[i+2]; r=.5*((2*p1)+(-p0+p2)*f+(2*p0-5*p1+4*p2-p3)*f*f+(-p0+3*p1-3*p2+p3)*f**3); return np.moveaxis(r,0,ax)
img=np.stack([np.clip(up(c),0,1).astype('f4') for c in col],2); nd=up(ndvi)
# ---- airport interior: replace blurred pavement halos by grass
bd=[shapely.Polygon(np.array(b).reshape(-1,2)).buffer(0) for b in ap.get('bound',[])] ; bm=np.asarray(mask(bd))>0
pv=[]
for p in ap['pave']:
    try: pv.append(shapely.Polygon(np.array(p['r'][0]).reshape(-1,2),[np.array(h).reshape(-1,2) for h in p['r'][1:] if len(h)>=6]).buffer(0))
    except Exception as e: pass
for r in ap['runways']: pv.append(shapely.LineString([e['p'] for e in r['ends']]).buffer(r['w']/2+8,cap_style='flat'))
pm=np.asarray(mask(pv))>0
near=distance_transform_edt(~pm[::4,::4])*8; near=np.asarray(Image.fromarray(near.astype('f4')).resize((N,N),Image.BILINEAR))
built=np.asarray(Image.fromarray(((lcs==50)*255).astype('uint8')).resize((N,N),Image.BILINEAR))/255. if 0 else None
gr=np.median(img[(bm)&(nd>.5)&~pm][::50],0) if ((bm)&(nd>.5)).any() else np.array([.35,.42,.25])
def buildings():   # only the rows that are used: a big city has a million outlines
    import gc; t=pq.ParquetFile(S+f'ov/{A}_building.parquet'); G=[]; T=[]
    for rb in t.iter_batches(60000,columns=['geometry','subtype','class','height','num_floors','min_height']):
        g=tolocal(shapely.from_wkb(np.array(rb.column(0).to_pylist(),dtype=object))); ar=shapely.area(g); c=shapely.centroid(g); D=np.hypot(shapely.get_x(c),shapely.get_y(c)); k=(ar>18)&((D<7000)|(ar>240)); G.append(g[k]); T.append(rb.filter(__import__('pyarrow').array(k)).drop_columns(['geometry']))
    import pyarrow as pa; gc.collect(); return np.concatenate(G),pa.Table.from_batches(T).to_pydict()
g_b,bp=buildings(); B=shapely.area(g_b); cen=shapely.centroid(g_b); bx,bz=shapely.get_x(cen),shapely.get_y(cen)
inb=(np.abs(bx)<HALF)&(np.abs(bz)<HALF); bmask=np.asarray(mask(g_b[inb]).filter(__import__('PIL.ImageFilter',fromlist=['x']).MaxFilter(3)))>0
wgr=np.clip((.52-nd)/.12,0,1)*np.clip((60-near)/25,0,1)*(bm&~pm)
bd4=distance_transform_edt(~bmask[::4,::4])*8; bd4=np.asarray(Image.fromarray(bd4.astype('f4')).resize((N,N),Image.BILINEAR)); wgr*=np.clip((bd4-25)/25,0,1)
n1=gaussian_filter(rng.standard_normal((N//4,N//4)).astype('f4'),6); n1=(zoom(n1/n1.std(),4,order=1)*.035).astype('f4'); wgr=wgr.astype('f4'); del near,bd4,nd
for k in range(3): img[...,k]=img[...,k]*(1-wgr)+(np.float32(gr[k])+n1)*wgr
del wgr,n1
im=Image.fromarray((np.clip(img,0,1)*255).astype('uint8')); d=ImageDraw.Draw(im)
# ---- water
g_w,wp=load('water',['subtype','class']); g_w=tolocal(g_w); hit=shapely.intersects(g_w,box); wm=Image.new('L',(N,N),0); wd=ImageDraw.Draw(wm)
for g,s in zip(g_w[hit],np.array(wp['subtype'],dtype=object)[hit]):
    if s in('human_made','physical','spring'): continue
    if g.geom_type in('LineString','MultiLineString'):
        wid={'river':3,'canal':2}.get(s,1)
        for l in (g.geoms if hasattr(g,'geoms') else [g]): wd.line([px(*c) for c in l.coords],fill=150,width=wid)
        continue
    g=g.intersection(box)
    for p in polys(g):
        wd.polygon([px(*c) for c in p.exterior.coords],fill=255)
        for h in p.interiors: wd.polygon([px(*c) for c in h.coords],fill=0)
wa=np.asarray(wm).astype('f4')/255; lcw=np.asarray(Image.fromarray(((lcs==80)*255).astype('uint8')).resize((N,N),Image.BICUBIC,box=(c0-f0,r0-g0,c1-f0,r1-g0)))/255.; wa=np.maximum(wa,np.clip(lcw*2-.7,0,1)*(wa<.9)*0+wa)
wa*=~pm
wa=wa.astype('f4'); arr=np.array(im)
for k,v in enumerate((28,52,62)): arr[...,k]=arr[...,k]*(1-wa)+v*wa
im=Image.fromarray(arr); d=ImageDraw.Draw(im)
# ---- roads (supersampled lines on a separate layer)
g_s,sp=load('segment',['subtype','class','road_flags']); g_s=tolocal(g_s); hit=np.nonzero(shapely.intersects(g_s,box))[0]
WD=dict(motorway=13,trunk=11,primary=9,secondary=8,tertiary=7,unclassified=5.5,residential=5.5,living_street=4.5,service=4,unknown=3.5,track=3,cycleway=2.6,pedestrian=4)
road=Image.new('L',(N,N),0); rd=ImageDraw.Draw(road); mark=Image.new('L',(N,N),0); mk=ImageDraw.Draw(mark); rail=Image.new('L',(N,N),0); rl=ImageDraw.Draw(rail); RO=[]
order=sorted(hit,key=lambda i:WD.get(sp['class'][i] or '',0))
for i in order:
    c=sp['class'][i]; fl=sp['road_flags'][i] or []
    tun=any('is_tunnel' in (f.get('values') or []) for f in fl)
    if tun: continue
    q=[px(*c) for c in shapely.get_coordinates(g_s[i])]
    if sp['subtype'][i]=='rail': 
        if c!='subway': rl.line(q,fill=255,width=3)
        continue
    w=WD.get(c)
    if not w: continue
    rd.line(q,fill={'service':170,'unknown':150,'track':110,'cycleway':130}.get(c,225),width=max(1,round(w/2)),joint='curve')
    if w>=9: mk.line(q,fill=120,width=1)
    if c in('motorway','trunk','primary','secondary') : RO.append([round(v,1) for p in shapely.simplify(g_s[i],2).coords for v in p]+[WD[c]])
from PIL import ImageFilter
ra=np.asarray(road.filter(ImageFilter.GaussianBlur(.6))).astype('f4')/255*~pm; arr=np.array(im)
for m,cc in((np.asarray(rail),(96,84,76)),(None,(92,93,96)),(np.asarray(mark),(190,190,185))):
    m=ra if m is None else m.astype('f4')*np.float32((.7 if cc[0]==96 else .6)/255)*~pm
    for k in range(3): arr[...,k]=np.clip(arr[...,k]*(1-m)+cc[k]*m,0,255)
T=N//2
for j in(0,1):
    for i in(0,1): Image.fromarray(arr[j*T:(j+1)*T,i*T:(i+1)*T]).save(O+f'terrain/{A}_near_{i}_{j}.webp',quality=70,method=5)
Image.fromarray((wa*255).astype('uint8')).resize((N//2,N//2),Image.BOX).save(O+f'terrain/{A}_near_water.png',optimize=True)
# ---- buildings: [u8 kind,u8 h/2? ...] cells of 1 km
dist=np.hypot(bx,bz); hh=[]
DEF=dict(shed=3,garage=3,garages=3,carport=3,allotment_house=3,houseboat=4,static_caravan=3,hangar=16,industrial=9,warehouse=11,office=22,hotel=28,apartments=13,terrace=8,detached=6,house=8,terminal=18,greenhouse=5,parking=14,church=16,hospital=20,commercial=9,retail=8,school=9,train_station=9,service=4,roof=5)
KIND=dict(industrial=2,warehouse=2,hangar=3,greenhouse=4,office=1,hotel=1,commercial=1,terminal=5,train_station=1,hospital=1,parking=2,retail=2)
dense=((B>18)&(dist<7000)).sum()/60000.; r1=4500/max(1,dense**.5); sel=(B>18)&((dist<r1)|((dist<7000)&(B>(55 if dense<1.2 else 90)))|((dist<10500)&(B>240))|((dist<14000)&(B>(1100 if dense<1.2 else 700))))
kc=bp['class']; ks=bp['subtype']
cells={}; cnt=0
for i in np.nonzero(sel)[0]:
    g=shapely.simplify(g_b[i],.35 if B[i]<2000 else .8)
    ps=polys(g)
    if not ps: continue
    p=max(ps,key=lambda q:q.area)
    if (bp['min_height'][i] or 0)>12 : pass
    h=bp['height'][i] or ((bp['num_floors'][i] or 0)*3.1+1.2 if bp['num_floors'][i] else None)
    c=kc[i]; 
    if not h: h=DEF.get(c) or (3 if B[i]<35 else 7 if B[i]<250 else 9 if B[i]<2500 else 11)
    if c in('bridge_structure',): continue
    h=min(max(h,2.4),170); x,z=np.array(p.exterior.coords)[:-1].T
    if len(x)>250 or len(x)<3: continue
    k=KIND.get(c); 
    if k is None: k=0 if (B[i]<420 or ks[i]=='residential') else (2 if B[i]>1500 and h<14 else 1)
    if c=='roof' : k=6
    pt=shapely.representative_point(p) if 0 else None
    if shapely.contains_xy(AIR:=globals().setdefault('_AIR',shapely.union_all([b.buffer(60) for b in bd]) if bd else shapely.box(0,0,0,0)),bx[i],bz[i]) and B[i]>1200: k=5 if (c not in('hangar','parking') and h<40 and B[i]>9000 and B[i]>0) else (3 if c=='hangar' else k)
    cx,cz=int(math.floor(bx[i]/1000)),int(math.floor(bz[i]/1000)); a=np.stack([x-cx*1000,z-cz*1000],1)
    if np.abs(a).max()>3200: continue
    # ensure ccw seen from above (x right, z down)
    if np.sum(x*np.roll(z,-1)-np.roll(x,-1)*z)<0: a=a[::-1]
    u_,v_=px(bx[i],bz[i]); rc=(np.clip(img[min(N-1,max(0,int(v_)-3)):int(v_)+4,min(N-1,max(0,int(u_)-3)):int(u_)+4].mean((0,1)),0,1)*255).astype(int) if 0<=u_<N and 0<=v_<N else np.array([120,118,114])
    cells.setdefault((cx,cz),[]).append((rc,k,min(255,int(bp['min_height'][i] or 0)),int(h*20),np.round(a*10).astype('<i2'))); cnt+=1
# ---- skylines: everything tall further away in the region, with the stepped shapes of the big towers
LM=json.load(open('landmarks.json')).get(A,[]); sky={}; ns=0
def tall(g,h,k,seed):
    global ns
    p=max(polys(shapely.simplify(g,.6)),key=lambda q:q.area,default=None)
    if p is None or p.area<30: return
    x,z=np.array(p.exterior.coords)[:-1].T; c=p.centroid; d=math.hypot(c.x,c.y)
    if len(x)>120 or len(x)<3 or any(math.hypot(c.x-P(q['lat'],q['lon'])[0],c.y-P(q['lat'],q['lon'])[1])<90 for q in LM): return
    if np.sum(x*np.roll(z,-1)-np.roll(x,-1)*z)<0: x,z=x[::-1],z[::-1]
    cx,cz=int(math.floor(c.x/1000)),int(math.floor(c.y/1000)); q=np.stack([x-cx*1000,z-cz*1000],1)
    if np.abs(q).max()>3200: return
    v=105+int(rng.integers(0,45)); (cells if d<14500 and h<70 else sky).setdefault((cx,cz,1 if h>=70 else 0) if not(d<14500 and h<70) else (cx,cz),[]).append((np.array([v,v,v-4]),k,0,int(min(h,560)*20),np.round(q*10).astype('<i2'))); ns+=1
import os
if os.path.exists(S+f'ov/{A}_tall.parquet'):
    g_t,tp=load('tall',['id','class','subtype','height','num_floors']); g_t=tolocal(g_t); g_p,pp=load('part',['building_id','height']); g_p=tolocal(g_p); has={}
    for i,b in enumerate(pp['building_id']): has.setdefault(b,[]).append(i)
    ct=shapely.centroid(g_t); dt=np.hypot(shapely.get_x(ct),shapely.get_y(ct)); at=shapely.area(g_t)
    for i in range(len(g_t)):
        h=tp['height'][i] or (tp['num_floors'][i] or 0)*3.2+1; ps=has.get(tp['id'][i],[])
        if dt[i]<14000 and h<70: continue   # already in the near set
        if h<70 and at[i]<220: continue
        k=0 if tp['subtype'][i]=='residential' or tp['class'][i] in('apartments','residential') else 1
        if ps:
            base=min([h]+[pp['height'][j]*.55 for j in ps]); tall(g_t[i],max(20,base),k,i)
            for j in ps: tall(g_p[j],pp['height'][j],k,j)
        else: tall(g_t[i],h,k,i)
out=bytearray(struct.pack('<4sI',b'BLD2',len(cells)+len(sky)))
for (cx,cz,*fl),L in sorted(cells.items(),key=lambda q:math.hypot(q[0][0]+.5,q[0][1]+.5))+sorted(sky.items()):
    out+=struct.pack('<hhI',cx,cz,len(L)|((1 if not fl else 2+fl[0])-1<<30))
    for rc,k,mh,h,a in L: out+=struct.pack('<BBHHBBB',k,mh,h,len(a),*map(int,rc))+b'\0'+a.tobytes()
open(O+f'airports/{A}_buildings.bin','wb').write(out); print('skyline',ns)
# ---- trees
M=(lcs==10); ys,xs=np.nonzero(M); lon=x0+(xs+f0+.5)/W*(x1-x0); lat=y1-(ys+g0+.5)/H*(y1-y0); X=(lon-AP[A]['lon'])*kx; Z=-(lat-AP[A]['lat'])*ky
D=np.hypot(X,Z); pr=np.clip(1.25-D/9000,.12,1); 
X=np.concatenate([X+rng.uniform(-5,5,len(X)) for _ in range(2)]); Z=np.concatenate([Z+rng.uniform(-5,5,len(Z)) for _ in range(2)]); pr=np.tile(pr,2)*.55
ix=np.clip(((X+HALF)/2).astype(int),0,N-1); iz=np.clip(((Z+HALF)/2).astype(int),0,N-1)
k=(rng.random(len(X))<pr)&~bmask[iz,ix]&~pm[iz,ix]&(ra[iz,ix]<.2)&(wa[iz,ix]<.3)&(np.abs(X)<8000)&(np.abs(Z)<8000)
X,Z=X[k],Z[k]
for r in ap['runways']:
    a,b=np.array(r['ends'][0]['p']),np.array(r['ends'][1]['p']); u=(b-a)/np.linalg.norm(b-a); t=(X-a[0])*u[0]+(Z-a[1])*u[1]; s=np.abs((X-a[0])*u[1]-(Z-a[1])*u[0]); m=~((t>-400)&(t<np.linalg.norm(b-a)+400)&(s<110)); X,Z=X[m],Z[m]
if len(X)>140000: q=rng.permutation(len(X))[:140000]; X,Z=X[q],Z[q]
np.round(np.stack([X,Z],1)*4).astype('<i2').tofile(O+f'airports/{A}_trees.bin')
im.resize((1024,1024)).save(S+f'work/{A}_near.jpg'); Image.fromarray(arr).crop((3072,3072,5120,5120)).save(S+f'work/{A}_crop.jpg')
print(A,'buildings',cnt,len(out)//1024,'KB trees',len(X),'roads',len(RO),'grass',gr)
