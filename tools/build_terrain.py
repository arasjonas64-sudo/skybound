"""ESA WorldCover S2 composite + landcover + terrarium DEM -> terrain tiles (webp), water masks, height grids.
usage: build_terrain.py NAME      NAME = ICAO, ICAO_w (wide surroundings), EUR or USE.   Order: EUR/USE, then _w, then ICAO (inner edges meet the outer ground)."""
import numpy as np,sys,json,os
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt,map_coordinates
from geo import *
O='/home/user/skybound/assets/terrain/'; SEA=np.array([.085,.19,.25],'f4')
def color(x,a=''):   # deserts are much brighter than Europe
    x=x.astype('f4'); lo=np.array([150,230,190])[:,None,None]; hi=np.array([5000,4500,4300] if a[:4] in('OMDB','ARA') else [2500,2400,2300])[:,None,None]
    return np.clip((x-lo)/(hi-lo),0,1)**(1/1.9)
def outer(a): return OVER_OF.get(a[:4],'EUR') if a.endswith('_w') else a+'_w'
def grid_at(name,lon,lat):   # sample an already built coarser height grid
    m=json.load(open(O+name+'.json')); n1,n0=m['dem']; d=np.fromfile(O+name+'_dem.bin','<i2').reshape(n0,n1)/m['u']; x0,y0,x1,y1=m['bbox']
    return map_coordinates(d,[(y1-lat)/(y1-y0)*(n0-1),(lon-x0)/(x1-x0)*(n1-1)],order=1,mode='nearest')
def region(a):
    big=a in OVER; wide=a.endswith('_w'); ic=a[:4]; box=OVER[a] if big else WIDE[ic] if wide else R[a]
    raw=np.load(S+f'sat/{a}.npy',mmap_mode='r'); H,W=raw.shape[1:]; no=np.asarray(raw[:3]).sum(0)<30; lc=np.load(S+f'sat/{a}_lc.npy')
    snow=lc==70; wat=(lc==80)|no; wm=gaussian_filter(wat.astype('f4'),.8); c=color(np.asarray(raw[:3]),a)
    for k in range(3):   # water: keep a hint of shallow tint, otherwise uniform sea colour
        sh=np.clip(c[k],0,.6)*.30+SEA[k]*.70; sh[no]=SEA[k]; sh=gaussian_filter(sh,6); c[k]=c[k]*(1-wm)+sh*wm
    im=(np.clip(c,0,1)*255).astype('uint8').transpose(1,2,0); nx=8 if big and a=='EUR' else 2 if big or wide else 4; ny=nx; tw,th=W//nx,H//ny
    for j in range(ny):
        for i in range(nx): Image.fromarray(im[j*th:(j+1)*th,i*tw:(i+1)*tw]).save(O+f'{a}_{i}_{j}.webp',quality=74 if big or wide else 70,method=5)
    ww=(3072,2688) if a=='EUR' else (W//2,H//2) if big else (1280,1280) if wide else (W//2,H//2)
    Image.fromarray((wm*255).astype('uint8')).resize(ww,Image.BILINEAR if not big else Image.BOX).quantize(24,dither=0).convert('L').save(O+f'{a}_water.png',optimize=True)
    d=np.load(S+f'sat/{a}_dem.npy'); n0,n1=d.shape; x0,y0,x1,y1=box; la=np.linspace(y1,y0,n0); lo=np.linspace(x0,x1,n1)
    ws=np.asarray(Image.fromarray((wat*255).astype('uint8')).resize((n1,n0),Image.BOX))/255.; low=-7. if ic in('EHAM','EKCH','EUR') else 0.
    d=np.maximum(d,low); d=np.where((ws>.6)&(d<4),np.minimum(d,0) if ic in('EHAM','EKCH') else 0,d)
    if not big and not wide:   # field elevation under the airport, back to the real ground a little further out
        P=proj(a); kx,ky=scale(a); X=(lo-AP[a]['lon'])*kx; Z=-(la-AP[a]['lat'])*ky; X,Z=np.meshgrid(X,Z); ap=json.load(open(O+f'../airports/{a}.json')); Q=np.full(X.shape,1e9)
        for r in ap['runways']:
            p,q=np.array(r['ends'][0]['p']),np.array(r['ends'][1]['p']); L=np.linalg.norm(q-p); u=(q-p)/L; t=np.clip((X-p[0])*u[0]+(Z-p[1])*u[1],-200,L+200); Q=np.minimum(Q,np.hypot(X-p[0]-u[0]*t,Z-p[1]-u[1]*t))
        V=np.concatenate([np.array(p['r'][0]).reshape(-1,2)[::3] for p in ap['pave']]+[np.array([s['p'] for s in ap['stands']])])
        from scipy.spatial import cKDTree
        Q=np.minimum(Q,cKDTree(V).query(np.stack([X.ravel(),Z.ravel()],1))[0].reshape(X.shape)); w=np.clip((Q-300)/1500,0,1); w=w*w*(3-2*w); e=AP[a]['elev']*.3048; d=e*(1-w)+d*w
    if not big:   # meet the coarser ground at the edge
        n=14; I,J=np.meshgrid(np.arange(n1),np.arange(n0)); e=np.minimum(np.minimum(I,n1-1-I),np.minimum(J,n0-1-J)); w=np.clip((e-2)/n,0,1); LO,LA=np.meshgrid(lo,la); d=d*w+grid_at(outer(a),LO,LA)*(1-w)
    u=6 if big or wide else 7 if d.max()>3200 else 10; (np.round(d*u).astype('<i2')).tofile(O+f'{a}_dem.bin')
    json.dump(dict(bbox=[round(v,6) for v in box],nx=nx,ny=ny,dem=[n1,n0],u=u),open(O+f'{a}.json','w')); print(a,im.shape,im.mean((0,1)).round(),'height',d.min().round(1),d.max().round(1),round(sum(os.path.getsize(O+f) for f in os.listdir(O) if f.startswith(a+'_') and (wide or '_w' not in f))/1e6,1),'MB',flush=True)
if __name__=="__main__":
    for a in sys.argv[1:]: region(a)
