"""Tree sheet: 16 summer trees, 512 px each (8 x 2), picture and surface direction. Source: FlightGear base data, Textures/Trees (GPL v2).
usage: build_trees.py DIR_WITH_FLIGHTGEAR_TEXTURES"""
import sys,os,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
D=sys.argv[1]; O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'assets/textures/')
# file, column, columns in the sheet, brightness, colour pull (r,g,b)
T=[('deciduous',0,4,.92,(.95,.92,1)),('deciduous',1,4,1,(1.05,.95,1)),('deciduous',2,4,.95,(.98,.94,1)),('deciduous-alt',0,4,1.05,(1,1,1)),('deciduous-alt',1,4,1.05,(1,1,1)),('deciduous-alt',2,4,1,(.94,1,1)),('deciduous-alt',3,4,1.05,(1,1,1)),('mixed',3,4,.72,(1.02,.86,.95)),
('coniferous',0,8,1.15,(1,1,.95)),('coniferous',2,8,1.15,(1,1,.95)),('coniferous-alt',1,8,1.1,(1,1,1)),('coniferous-alt',4,8,1.1,(1,1,1)),('mediterranean-mixed',1,8,1.1,(1,1,.95)),('mediterranean-mixed',3,8,1.15,(1,1,.95)),('mediterranean-mixed',4,8,1.1,(1,1,.95)),('mediterranean-evergreen',4,8,1.1,(1,1,.95))]
C=512; col=np.zeros((C*2,C*8,4),'uint8'); nor=np.zeros((C*2,C*8,3),'uint8'); nor[...]=(128,128,255)
for i,(f,c,n,br,t) in enumerate(T):
    a=Image.open(f'{D}/Trees/{f}.png').convert('RGBA'); m=Image.open(f'{D}/Trees/{f}-normal.png').convert('RGB').resize(a.size); w=a.width//n; h=a.height//4; b=(c*w,3*h,c*w+w,4*h); a,m=a.crop(b),m.crop(b); s=C/h; q=(round(w*s),C); a,m=a.resize(q,Image.LANCZOS),m.resize(q,Image.LANCZOS)
    A=np.zeros((C,C,4),'f4'); M=np.zeros((C,C,3),'f4'); M[...]=(128,128,255); x=(C-q[0])//2; A[:,x:x+q[0]]=np.asarray(a); M[:,x:x+q[0]]=np.asarray(m)
    al=A[...,3]; op=al>120; ix=distance_transform_edt(~op,return_distances=False,return_indices=True); rgb=A[...,:3][ix[0],ix[1]]; M=M[ix[0],ix[1]]      # colour runs on past the edge, so no dark rims
    rgb=np.clip(rgb*br*np.array(t),0,255); den=gaussian_filter(op.astype('f4'),14); rgb*=(1.12-.30*np.clip(den,0,1))[...,None]                       # deeper shade inside the crown
    al[C-3:]*=1; col[i//8*C:i//8*C+C,i%8*C:i%8*C+C]=np.dstack([rgb,al]).clip(0,255).astype('uint8'); nor[i//8*C:i//8*C+C,i%8*C:i%8*C+C]=M.clip(0,255).astype('uint8')
Image.fromarray(col).save(O+'trees.webp',quality=88,method=5,exact=True); Image.fromarray(nor).save(O+'trees_n.webp',quality=82,method=5); print([os.path.getsize(O+f)//1024 for f in('trees.webp','trees_n.webp')],'KB')
