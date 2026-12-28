"""Downloads what the terrain builders need: ESA WorldCover Sentinel-2 composite + land cover (CC BY 4.0), AWS terrain tiles, Overture Maps.
usage: fetch_region.py sat|lc|dem|ov NAME      NAME = ICAO, ICAO_w (wide surroundings), EUR or USE"""
import sys,math,io,os,time,urllib.request,numpy as np
from concurrent.futures import ThreadPoolExecutor
from geo import *
k,name=sys.argv[1:3]
if name in OVER: box=OVER[name]; W,H,N=dict(EUR=(8192,7168,(785,1441)),USE=(2048,2560,(281,361))).get(name,(2048,2048,(321,321))); z=8
elif name.endswith('_w'): box=WIDE[name[:-2]]; W=H=2560; N=(513,513); z=9
else: box=R[name]; W,H=7680,7560; N=(641,641); z=11
x0,y0,x1,y1=box; ns=lambda la:f"{'N' if la>=0 else 'S'}{abs(la):02d}"; ew=lambda lo:f"{'E' if lo>=0 else 'W'}{abs(lo):03d}"
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1')
def span(lo,la,s): 
    a0,a1=max(x0,lo),min(x1,lo+s); b0,b1=max(y0,la),min(y1,la+s)
    return a0,b0,a1,b1,round((a0-x0)/(x1-x0)*W),round((a1-x0)/(x1-x0)*W),round((y1-b1)/(y1-y0)*H),round((y1-b0)/(y1-y0)*H)
if k in('sat','lc'):
    import rasterio; from rasterio.windows import from_bounds; from rasterio.enums import Resampling as Q
    s=1 if k=='sat' else 3; out=np.zeros((4,H,W),'uint16') if k=='sat' else np.full((H,W),0,'uint8'); miss=[]
    def one(t):
        la,lo=t; T=ns(la)+ew(lo); a0,b0,a1,b1,c0,c1,r0,r1=span(lo,la,s)
        if c1<=c0 or r1<=r0: return
        u=f"https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/{ns(la)}/ESA_WorldCover_10m_2021_v200_{T}_S2RGBNIR.tif" if k=='sat' else f"https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{T}_Map.tif"
        for go in range(3):
            try:
                with rasterio.open(u) as d:
                    w=from_bounds(a0,b0,a1,b1,d.transform)
                    if k=='sat': out[:,r0:r1,c0:c1]=d.read(window=w,out_shape=(4,r1-r0,c1-c0),resampling=Q.average if W/(x1-x0)<6000 else Q.bilinear)
                    else: out[r0:r1,c0:c1]=d.read(1,window=w,out_shape=(r1-r0,c1-c0),resampling=Q.nearest)
                return
            except Exception as e:
                if '404' in str(e) or 'not recognized' in str(e) or 'does not exist' in str(e): miss.append(T); return
                time.sleep(1); err=str(e)
        print('FAILED',T,err[:120],flush=True)
    f=lambda a:math.floor(a/s)*s; ts=[(la,lo) for la in range(f(y0),math.ceil(y1),s) for lo in range(f(x0),math.ceil(x1),s)]
    with ThreadPoolExecutor(24) as ex: list(ex.map(one,ts))
    if k=='lc': out[out==0]=80
    np.save(S+f"sat/{name}{'_lc' if k=='lc' else ''}.npy",out); print(name,k,out.shape,'tiles',len(ts),'sea/missing',len(miss),miss[:8],flush=True)
elif k=='dem':
    from PIL import Image; from scipy.ndimage import map_coordinates,gaussian_filter
    n=2**z; tx=lambda lo:(lo+180)/360*n; ty=lambda la:(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
    X0,X1,Y0,Y1=int(tx(x0)),int(tx(x1)),int(ty(y1)),int(ty(y0)); A=np.zeros(((Y1-Y0+1)*256,(X1-X0+1)*256),'f4')
    def one(t):
        x,y=t
        for go in range(5):
            try: d=urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png',timeout=40).read(); break
            except Exception as e: time.sleep(1+go); err=e
        else: raise err
        im=np.asarray(Image.open(io.BytesIO(d)).convert('RGB')).astype('f4'); A[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=im[...,0]*256+im[...,1]+im[...,2]/256-32768
    with ThreadPoolExecutor(24) as ex: list(ex.map(one,[(x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]))
    step=(y1-y0)/(N[0]-1)/(180/n/256*math.cos(math.radians((y0+y1)/2))*2); A=gaussian_filter(A,max(.6,step*.45)); la=np.linspace(y1,y0,N[0]); lo=np.linspace(x0,x1,N[1])
    yy=np.array([ty(v)-Y0 for v in la])*256-.5; xx=np.array([tx(v)-X0 for v in lo])*256-.5
    B=map_coordinates(A,np.meshgrid(yy,xx,indexing='ij'),order=1,mode='nearest'); np.save(S+f'sat/{name}_dem.npy',B); print(name,'dem',B.shape,'smooth',round(step*.45,2),B.min(),B.max(),flush=True)
elif k=='ov':   # near map in full, plus everything tall in the whole region (skylines)
    import pyarrow.fs as pf,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.parquet as pq
    rel=sys.argv[3]; kx,ky=scale(name); A=AP[name]; m=14800; nb=(A['lon']-m/kx,A['lat']-m/ky,A['lon']+m/kx,A['lat']+m/ky); m=9000; sb=(A['lon']-m/kx,A['lat']-m/ky,A['lon']+m/kx,A['lat']+m/ky)
    fs=pf.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'),tls_ca_file_path='/root/.ccr/ca-bundle.crt')
    F=lambda b:(pc.field('bbox','xmin')<b[2])&(pc.field('bbox','xmax')>b[0])&(pc.field('bbox','ymin')<b[3])&(pc.field('bbox','ymax')>b[1])
    want=['id','geometry','subtype','class','height','num_floors','min_height','roof_shape','road_flags','has_parts','building_id']
    def get(theme,typ,f,out):
        t=time.time(); d=ds.dataset(f'overturemaps-us-west-2/release/{rel}/theme={theme}/type={typ}/',filesystem=fs,format='parquet')
        tb=d.to_table(columns=[c for c in want if c in d.schema.names],filter=f,batch_readahead=2,fragment_readahead=4); pq.write_table(tb,S+f'ov/{name}_{out}.parquet'); print(name,out,tb.num_rows,round(time.time()-t),'s',flush=True)
    if name in CITY: la,lo=CITY[name]; cb=(lo-4500/kx,la-4500/ky,lo+4500/kx,la+4500/ky)
    for q in sys.argv[4:]:
        if q=='city': [get(t,y,F(cb),'c'+y) for t,y in(('buildings','building'),('transportation','segment'),('base','water')) if not os.path.exists(S+f'ov/{name}_c{y}.parquet')]
        if q=='building': get('buildings','building',F(nb),'building')
        if q=='tall': get('buildings','building',F(box)&((pc.field('height')>24)|(pc.field('num_floors')>7)),'tall')
        if q=='part': get('buildings','building_part',F(box)&(pc.field('height')>70),'part')
        if q=='segment': get('transportation','segment',F(sb),'segment')
        if q=='water': get('base','water',F(sb),'water')
