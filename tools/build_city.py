"""City centres in detail: 2 m/px ground with real streets and water, and every building. usage: build_city.py ICAO..."""
import numpy as np,sys,json,struct,math,pyarrow.parquet as pq,shapely
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import zoom
from geo import *
from build_terrain import color
O='/home/user/skybound/assets/'; HALF=4096.; N=4096
WD=dict(motorway=13,trunk=12,primary=11,secondary=10,tertiary=9,unclassified=7,residential=7,living_street=6,service=4,pedestrian=6,unknown=3,footway=1.6,path=1.6)
DEF=dict(church=18,cathedral=35,hotel=24,office=24,apartments=17,house=9,terrace=10,school=12,hospital=20,garage=3,garages=3,roof=5,shed=3,museum=18,train_station=14)
def polys(g): return [g] if g.geom_type=='Polygon' else [q for q in getattr(g,'geoms',[]) if q.geom_type=='Polygon']
def build(A):
    kx,ky=scale(A); la,lo=CITY[A]; ox,oz=round((lo-AP[A]['lon'])*kx),round(-(la-AP[A]['lat'])*ky); rng=np.random.default_rng(3)
    loc=lambda g:shapely.transform(g,lambda c:np.stack([(c[:,0]-AP[A]['lon'])*kx-ox,-(c[:,1]-AP[A]['lat'])*ky-oz],1)); px=lambda x,z:((x+HALF)/2,(z+HALF)/2)
    def load(t,cols): tb=pq.read_table(S+f'ov/{A}_c{t}.parquet'); return loc(shapely.from_wkb(np.array(tb['geometry'].to_pylist(),dtype=object))),{c:tb[c].to_pylist() if c in tb.column_names else [None]*tb.num_rows for c in cols}
    # satellite colours
    raw=np.load(S+f'sat/{A}.npy',mmap_mode='r'); H,W=raw.shape[1:]; x0,y0,x1,y1=R[A]; lonx=lambda x:(AP[A]['lon']+(x+ox)/kx-x0)/(x1-x0)*W; laty=lambda z:(y1-(AP[A]['lat']-(z+oz)/ky))/(y1-y0)*H
    c0,c1,r0,r1=lonx(-HALF),lonx(HALF),laty(-HALF),laty(HALF); f0,g0=int(c0)-4,int(r0)-4; sub=np.asarray(raw[:,g0:int(r1)+5,f0:int(c1)+5]).astype('f4'); nd=(sub[3]-sub[0])/(sub[3]+sub[0]+1)
    up=lambda a:np.asarray(Image.fromarray(a.astype('f4')).resize((N,N),Image.BICUBIC,box=(c0-f0,r0-g0,c1-f0,r1-g0)))
    img=np.stack([np.clip(up(c),0,1) for c in color(sub[:3],A)],2).astype('f4'); nd=up(nd)
    gb,bp=load('building',['id','subtype','class','height','num_floors']); B=shapely.area(gb); ce=shapely.centroid(gb); bx,bz=shapely.get_x(ce),shapely.get_y(ce)
    # between the houses: pavement grey where nothing grows, sharper green where it does
    n=zoom(rng.standard_normal((N//4,N//4)).astype('f4'),4,order=1)*.012; g=np.clip((nd-.28)/.16,0,1); m=(1-g)*.62; pav=np.array([.44,.43,.42],'f4')
    for k in range(3): img[...,k]=img[...,k]*(1-m)+(pav[k]+n)*m
    im=Image.fromarray((np.clip(img,0,1)*255).astype('uint8')); del img,n
    gw,wp=load('water',['subtype']); wm=Image.new('L',(N,N),0); d=ImageDraw.Draw(wm)
    for q,s in zip(gw,wp['subtype']):
        if s in('human_made','physical','spring') or 'Line' in q.geom_type or q.geom_type=='Point': continue
        for p in polys(q):
            d.polygon([px(*c) for c in p.exterior.coords],fill=255)
            for h in p.interiors: d.polygon([px(*c) for c in h.coords],fill=0)
    wa=np.asarray(wm).astype('f4')/255; gs,sp=load('segment',['subtype','class','road_flags']); road=Image.new('L',(N,N),0); rd=ImageDraw.Draw(road); mark=Image.new('L',(N,N),0); mk=ImageDraw.Draw(mark); rail=Image.new('L',(N,N),0); rl=ImageDraw.Draw(rail)
    for i in sorted(range(len(gs)),key=lambda i:WD.get(sp['class'][i] or '',0)):
        fl=[v for f in(sp['road_flags'][i] or []) for v in(f.get('values') or [])]; c=sp['class'][i]
        if 'is_tunnel' in fl: continue
        q=[px(*c_) for c_ in shapely.get_coordinates(gs[i])]
        if len(q)<2: continue
        if sp['subtype'][i]=='rail':
            if c!='subway': rl.line(q,fill=230,width=3)
            continue
        w=WD.get(c)
        if not w: continue
        rd.line(q,fill=255 if w>=6 else 120,width=max(1,round(w/2)),joint='curve')
        if w>=10: mk.line(q,fill=110,width=1)
    a=np.array(im); br=np.asarray(road.filter(ImageFilter.GaussianBlur(.6))).astype('f4')/255
    for m,cc in((wa,(28,52,62)),(np.asarray(rail).astype('f4')/255*.75,(92,82,76)),(br,(70,71,75)),(np.asarray(mark).astype('f4')/255*.6,(190,190,185))):
        for k in range(3): a[...,k]=np.clip(a[...,k]*(1-m)+cc[k]*m,0,255)
    Image.fromarray(a).save(O+f'terrain/{A}_city.webp',quality=70,method=5); Image.fromarray((wa*(1-br)*255).astype('uint8')).resize((2048,2048),Image.BOX).quantize(16,dither=0).convert('L').save(O+f'terrain/{A}_city_water.png',optimize=True); json.dump(dict(x=ox,z=oz,half=HALF),open(O+f'terrain/{A}_city.json','w'))
    # buildings that are not already in the skyline
    LM=json.load(open('landmarks.json')).get(A,[]); cells={}; cnt=0; sel=np.nonzero((np.abs(bx)<HALF)&(np.abs(bz)<HALF)&(B>70))[0]
    if len(sel)>26000: sel=sel[np.argsort(-B[sel])[:26000]]
    for i in sel:
        h=bp['height'][i]; f=bp['num_floors'][i]; c=bp['class'][i]
        if ((h or 0)>24 or (f or 0)>7) and ((h or f*3.2+1)>=70 or B[i]>=220): continue
        if any(math.hypot(bx[i]+ox-(q['lon']-AP[A]['lon'])*kx,bz[i]+oz+(q['lat']-AP[A]['lat'])*ky)<90 for q in LM) or c=='bridge_structure': continue
        h=min(60,h or (f*3.1+1.2 if f else DEF.get(c) or (5 if B[i]<90 else 13+float(rng.random())*6)))
        ps=polys(shapely.simplify(gb[i],.8 if B[i]<900 else 1.4))
        if not ps: continue
        x,z=np.array(max(ps,key=lambda q:q.area).exterior.coords)[:-1].T
        if not 3<=len(x)<=120: continue
        if np.sum(x*np.roll(z,-1)-np.roll(x,-1)*z)<0: x,z=x[::-1],z[::-1]
        X,Z=bx[i]+ox,bz[i]+oz; cx,cz=int(math.floor(X/1000)),int(math.floor(Z/1000)); q=np.stack([x+ox-cx*1000,z+oz-cz*1000],1)
        if np.abs(q).max()>3200: continue
        k=0 if bp['subtype'][i]=='residential' or c in('apartments','residential','house','terrace') or (c is None and B[i]<500) else 1; u,v=px(bx[i],bz[i]); rc=(np.array(a[int(v),int(u)],int)+160)//2+int(rng.integers(-14,14))
        cells.setdefault((cx,cz),[]).append((np.clip(rc,0,255),k,0,int(h*20),np.round(q*10).astype('<i2'))); cnt+=1
    out=bytearray(struct.pack('<4sI',b'BLD2',len(cells)))
    for (cx,cz),L in sorted(cells.items()):
        out+=struct.pack('<hhI',cx,cz,len(L)|1<<30)
        for rc,k,mh,h,q in L: out+=struct.pack('<BBHHBBB',k,mh,h,len(q),*map(int,rc))+b'\0'+q.tobytes()
    open(O+f'airports/{A}_city.bin','wb').write(out); Image.fromarray(a).resize((900,900)).save(S+f'work/{A}_city.jpg'); print(A,'at',ox,oz,'buildings',cnt,'of',len(sel),len(out)//1024,'KB',flush=True)
for a in sys.argv[1:]: build(a)
