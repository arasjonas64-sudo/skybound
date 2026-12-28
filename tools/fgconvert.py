#!/usr/bin/env python3
"""Convert a FlightGear aircraft (AC3D + animation XML) into <out>.json + <out>.bin + textures.
All geometry is baked into aircraft space (three.js axes: +X right, +Y up, -Z forward); every
animation keeps its axis/centre in that same space so the runtime only multiplies matrices."""
import sys, os, re, json, math, struct
import xml.etree.ElementTree as ET
import numpy as np
def fnum(x):
    try: return float(x)
    except (TypeError,ValueError):
        m=re.match(r'\s*[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?',x or ''); return float(m.group()) if m else 0.0
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def openimg(p):
    try: im=Image.open(p); im.load(); return im
    except Exception:  # SGI files with two channels and other odd ones: let ImageMagick read them
        import subprocess, io
        return Image.open(io.BytesIO(subprocess.run(['convert',p,'png:-'],check=True,capture_output=True).stdout))

class Conv:
    def __init__(s, cfg):
        s.cfg=cfg; s.anims=[]; s.items=[]; s.props=set(); s.accache={}; s.missing=set(); s.static=cfg.get('static',{})
    # ---------- path resolution
    def resolve(s,p,base):
        p=p.strip().replace('\\','/')
        c=[os.path.join(base,p)]
        for pre,real in s.cfg['roots']:
            if p.startswith(pre): c.insert(0,os.path.join(real,p[len(pre):]))
        c.append(os.path.join(s.cfg['fgdata'],p)); c.append(os.path.join(s.cfg['root'],p))
        for x in c:
            if os.path.isfile(x): return x
        for x in c:   # case-insensitive last component
            d=os.path.dirname(x)
            if os.path.isdir(d):
                for f in os.listdir(d):
                    if f.lower()==os.path.basename(x).lower(): return os.path.join(d,f)
        s.missing.add(p); return None
    # ---------- property list xml -> element tree with includes expanded
    def load(s,path):
        try: r=ET.parse(path).getroot()
        except ET.ParseError:
            t=open(path,encoding='latin-1').read(); t=re.sub(r'<!--.*?-->','',t,flags=re.S)
            try:r=ET.fromstring(t)
            except ET.ParseError as e: print('XML fail',path,e); return ET.Element('PropertyList')
        s.expand(r,os.path.dirname(path)); return r
    def expand(s,e,base):
        for c in list(e): s.expand(c,base)
        inc=e.attrib.pop('include',None)
        if inc:
            f=s.resolve(inc,base)
            if f: s.merge(e,s.load(f))
    def merge(s,dst,src):
        # FG semantics: included tree first, local nodes override by (tag, n)
        def idx(e):
            cnt={}; out={}
            for c in e:
                n=c.get('n'); k=int(n) if n and n.isdigit() else cnt.get(c.tag,0); cnt[c.tag]=max(cnt.get(c.tag,0),k+1); out[(c.tag,k)]=c
            return out
        multi={'animation','model','object-name','entry','effect'}
        have=idx(dst); k=0
        for key,c in idx(src).items():
            m=have.get(key)
            if m is not None and (c.tag not in multi or m.get('n')): 
                if len(c) and (len(m) or not (m.text or '').strip()): s.merge(m,c)
                elif not len(m) and not (m.text or '').strip() and not m.get('alias'): m.text=c.text
            else: dst.insert(k,c); k+=1
    def text(s,e,root,parents,depth=0):
        if e is None: return None
        a=e.get('alias')
        if a and depth<6:
            n=s.follow(e,a,root,parents)
            if n is not None: return s.text(n,root,parents,depth+1)
            return None
        return (e.text or '').strip()
    def follow(s,e,a,root,parents):
        if a.startswith('/'): cur=root; parts=a.strip('/').split('/')
        else: cur=e; parts=a.split('/')
        # NB: in FG the alias path is relative to the node carrying it
        for p in parts:
            if cur is None: return None
            if p in('.',''): continue
            if p=='..': cur=parents.get(cur); continue
            m=re.match(r'([^\[]+)(?:\[(\d+)\])?$',p); nm,ix=m.group(1),int(m.group(2) or 0)
            ls=[c for c in cur if c.tag==nm]; cur=ls[ix] if ix<len(ls) else None
        return cur
    # ---------- AC3D
    def ac(s,path):
        if path in s.accache: return s.accache[path]
        L=open(path,encoding='latin-1').read().split('\n'); i=1; mats=[]
        def f3(t): return np.array([float(x) for x in t[:3]])
        def obj():
            nonlocal i
            typ=L[i].split()[1] if len(L[i].split())>1 else 'poly'; i+=1
            o=dict(type=typ,name='',loc=np.zeros(3),rot=np.eye(3),tex=None,rep=(1,1),off=(0,0),crease=61.0,V=None,S=[],kids=[])
            while i<len(L):
                ln=L[i].strip(); t=ln.split()
                if not t: i+=1; continue
                k=t[0]
                if k=='name': o['name']=ln[5:].strip().strip('"')
                elif k=='loc': o['loc']=f3(t[1:])
                elif k=='rot': o['rot']=np.array([float(x) for x in t[1:10]]).reshape(3,3)
                elif k=='texture': o['tex']=ln[8:].strip().strip('"')
                elif k=='texrep': o['rep']=(float(t[1]),float(t[2]))
                elif k=='texoff': o['off']=(float(t[1]),float(t[2]))
                elif k=='crease': o['crease']=float(t[1])
                elif k=='data': i+=1
                elif k=='numvert':
                    n=int(t[1]); o['V']=np.array([[float(x) for x in L[i+1+j].split()[:3]] for j in range(n)]).reshape(-1,3); i+=n
                elif k=='numsurf':
                    ns=int(t[1]); i+=1
                    for _ in range(ns):
                        while not L[i].strip().startswith('SURF'): i+=1
                        fl=int(L[i].split()[1],16); i+=1; m=0
                        if L[i].strip().startswith('mat'): m=int(L[i].split()[1]); i+=1
                        nr=int(L[i].split()[1]); R=[]
                        for j in range(nr):
                            q=L[i+1+j].split(); R.append((int(q[0]),float(q[1]),float(q[2])))
                        i+=1+nr; o['S'].append((fl,m,R))
                    continue
                elif k=='kids':
                    n=int(t[1]); i+=1
                    for _ in range(n):
                        while i<len(L) and not L[i].strip().startswith('OBJECT'): i+=1
                        if i>=len(L): break
                        o['kids'].append(obj())
                    return o
                i+=1
            return o
        root=None
        while i<len(L):
            ln=L[i].strip()
            if ln.startswith('MATERIAL'):
                nm=re.match(r'MATERIAL\s+("[^"]*"|\S+)',ln); q=ln[nm.end():].split()
                d={}; k=None
                for w in q:
                    if re.match(r'^[a-zA-Z]',w): k=w; d[k]=[]
                    else: d[k].append(fnum(w))
                mats.append(dict(rgb=d.get('rgb',[1,1,1]),emis=d.get('emis',[0,0,0]),spec=d.get('spec',[0,0,0]),shi=d.get('shi',[10])[0],trans=d.get('trans',[0])[0])); i+=1
            elif ln.startswith('OBJECT'): root=obj(); break
            else: i+=1
        s.accache[path]=(mats,root); return mats,root
    # ---------- conditions / expressions
    def cond(s,e,root,par):
        out=[]
        for c in e:
            t=c.tag
            if t in('and','or','not'): 
                k=s.cond(c,root,par); 
                if t=='or':
                    ks=[ (['and']+[s.cond1(q,root,par)]) if 0 else s.cond1(q,root,par) for q in c]; out.append(['or']+[q for q in ks if q is not None])
                elif t=='not': out.append(['not',k])
                else: out.append(k)
            else:
                q=s.cond1(c,root,par)
                if q is not None: out.append(q)
        return ['and']+out
    def cond1(s,c,root,par):
        t=c.tag
        if t in('and','or','not'):
            tmp=ET.Element('x'); tmp.append(c); par[c]=par.get(c); return s.cond(tmp,root,par)[1]
        if t=='property':
            p=s.pn(s.text(c,root,par)); 
            return ['p',p] if p else False
        if t in('equals','not-equals','greater-than','less-than','greater-than-equals','less-than-equals'):
            a=[]
            for q in c:
                x=s.text(q,root,par)
                if q.tag=='property': p=s.pn(x); a.append(['p',p] if p else 0)
                elif q.tag in('value','expression'):
                    try:a.append(float(x))
                    except: a.append({'true':1,'false':0}.get(x,x))
            if len(a)<2: return None
            return [t]+a[:2]
        return None
    def pn(s,p):
        if not p: return None
        p=p.strip().lstrip('/'); p=p.replace('[0]',''); s.props.add(p); return p
    def fold(s,c):
        """evaluate against static props: True/False or residual"""
        if not isinstance(c,list): return bool(c) if isinstance(c,(int,float,bool)) else c
        k=c[0]
        if k=='p':
            for rx,v in s.static.items():
                if re.fullmatch(rx,c[1]): return bool(v)
            return c
        if k in('and','or'):
            r=[]
            for q in c[1:]:
                f=s.fold(q)
                if f is True:
                    if k=='or': return True
                elif f is False:
                    if k=='and': return False
                else: r.append(f)
            if not r: return k=='and'
            return r[0] if len(r)==1 else [k]+r
        if k=='not':
            f=s.fold(c[1]); return (not f) if isinstance(f,bool) else ['not',f]
        a=[]
        for q in c[1:]:
            if isinstance(q,list):
                v=None
                for rx,x in s.static.items():
                    if re.fullmatch(rx,q[1]): v=x
                a.append(v if v is not None else q)
            else: a.append(q)
        if any(isinstance(q,list) for q in a): return [k]+a
        try:
            x,y=a
            if isinstance(x,str)!=isinstance(y,str): x,y=str(x),str(y)
            return {'equals':x==y,'not-equals':x!=y,'greater-than':x>y,'less-than':x<y,'greater-than-equals':x>=y,'less-than-equals':x<=y}[k]
        except Exception: return False
    def expr(s,e,root,par):
        t=e.tag
        if t=='property': return ['p',s.pn(s.text(e,root,par))]
        if t=='value': return fnum(s.text(e,root,par))
        if t=='table':
            tb=[]
            for q in e:
                if q.tag=='entry': tb.append([float(q.find('ind').text),float(q.find('dep').text)])
            arg=[q for q in e if q.tag!='entry']
            return ['table',s.expr(arg[0],root,par) if arg else 0,tb]
        return [t]+[s.expr(q,root,par) for q in e]
    # ---------- animation -> runtime op
    OFFS={'x-m':0,'y-m':1,'z-m':2}
    def mkanim(s,a,M,root,par):
        g=lambda n:s.text(a.find(n),root,par)
        def fl(n,d=0.0):
            v=g(n)
            try:return float(v)
            except: return d
        t=(g('type') or '')
        cond=None; ce=a.find('condition')
        if ce is not None:
            cond=s.fold(s.cond(ce,root,par))
        if t in('select',): return dict(t='sel',c=cond) if cond is not None and cond is not True else None
        if t in('rotate','spin','knob','translate','slider','scale','textranslate','texrotate','material'):
            if cond is False: return None
        o=dict()
        if cond is not None and cond is not True: o['c']=cond
        an=a
        if t in('knob','slider'):
            q=a.find('animation')
        prop=s.pn(g('property')) or s.pn(g('input-property'))
        ex=a.find('expression')
        def ax():
            e=a.find('axis'); d=[0.,0.,0.]
            if e is not None:
                q={c.tag:s.text(c,root,par) for c in e}
                if 'x1-m' in q:
                    p1=np.array([fnum(str(q.get(k,0) or 0)) for k in('x1-m','y1-m','z1-m')]); p2=np.array([fnum(str(q.get(k,0) or 0)) for k in('x2-m','y2-m','z2-m')])
                    v=p2-p1; return v/(np.linalg.norm(v) or 1),(p1+p2)/2
                if 'object-name' in q: return 'obj',q['object-name']
                d=[fnum(str(q.get(k,0) or 0)) for k in('x','y','z')]
            return np.array(d),None
        def cen():
            e=a.find('center'); d=[0.,0.,0.]
            if e is not None:
                for c in e:
                    if c.tag in s.OFFS:
                        try:d[s.OFFS[c.tag]]=float(s.text(c,root,par))
                        except:pass
            return np.array(d)
        def table():
            e=a.find('interpolation')
            if e is None: return None
            tb=[]
            for q in e.iter('entry'):
                try: tb.append([float(q.find('ind').text),float(q.find('dep').text)])
                except: pass
            if e.find('entry') is None:
                f=e.text and e.text.strip()
            return sorted(tb) or None
        if t in('rotate','spin','knob'):
            A,c2=ax(); C=cen()
            if isinstance(A,str):
                ob=s.findobj(c2)
                if ob is None: return None
                A,C=ob
            elif c2 is not None and a.find('center') is None: C=c2
            n=np.linalg.norm(A)
            if n<1e-9: return None
            o.update(t='spin' if t=='spin' else 'rot',ax=(M[:3,:3]@(A/n)).round(6).tolist(),ce=(M[:3,:3]@C+M[:3,3]).round(6).tolist(),p=prop)
            o['f']=fl('factor',1.0); o['o']=fl('offset-deg',0)
            if t!='spin':
                if g('starting-pos-deg') : o['o']=fl('starting-pos-deg')
            if t=='spin' : pass
            tb=table(); 
            if tb:o['tb']=tb
            if g('min-deg') is not None:o['mn']=fl('min-deg')
            if g('max-deg') is not None:o['mx']=fl('max-deg')
        elif t in('translate','slider'):
            A,_=ax()
            if isinstance(A,str): return None
            n=np.linalg.norm(A)
            if n<1e-9: return None
            o.update(t='tr',ax=(M[:3,:3]@(A/n)).round(6).tolist(),p=prop,f=fl('factor',1.0),o=fl('offset-m',0))
            tb=table()
            if tb:o['tb']=tb
            if g('min-m') is not None:o['mn']=fl('min-m')
            if g('max-m') is not None:o['mx']=fl('max-m')
        elif t=='scale':
            C=cen(); o.update(t='sc',ce=(M[:3,:3]@C+M[:3,3]).round(6).tolist(),p=prop)
            v=[]
            for k in 'xyz': v.append([fl(k+'-factor',1 if not a.find(k+'-factor') is None else 0),fl(k+'-offset',1 if a.find(k+'-factor') is None else 0),fl(k+'-min',0)])
            # axes order fg(x,y,z)->three(z,x,y)
            o['v']=[v[1],v[2],v[0]]
        elif t in('textranslate','texrotate'):
            A,_=ax(); 
            if isinstance(A,str): return None
            o.update(t='tt' if t=='textranslate' else 'trr',ax=[float(x) for x in A],p=prop,f=fl('factor',1.0),o=fl('offset-m',0) or fl('offset-deg',0),step=fl('step',0),scroll=fl('scroll',0))
            C=cen(); o['ce']=C.tolist()
            tb=table()
            if tb:o['tb']=tb
            if g('bias'): o['bias']=fl('bias')
        elif t=='material':
            em=a.find('emission')
            if em is not None and em.find('factor-prop') is not None:
                q=s.pn(s.text(em.find('factor-prop'),root,par)); f=lambda n,d=1.: fnum(s.text(em.find(n),root,par) or str(d)) if em.find(n) is not None else d
                if q:o.update(t='em',p=q,rgb=[f('red',0),f('green',0),f('blue',0)])
                else: return None
            else: return None
        else: return None
        if ex is not None and len(ex): o['e']=s.expr(list(ex)[0],root,par); o.pop('p',None)
        elif not o.get('p') and o['t']!='em' : 
            if o['t'] in('rot','tr') : o['p']=None
        for rx,v in s.static.items():
            if o.get('p') and re.fullmatch(rx,o['p']): o['p']=None; o['k']=float(v)
        s.anims.append(o); return dict(t='op',i=len(s.anims)-1)
    def findobj(s,name):
        """line object used as axis"""
        def rec(o,T):
            T2=T@s.xf(o)
            if o['name']==name and o['V'] is not None and len(o['V'])>=2:
                V=(T2[:3,:3]@o['V'].T).T+T2[:3,3]; V=np.stack([V[:,0],-V[:,2],V[:,1]],1); d=V[1]-V[0]; return d/(np.linalg.norm(d) or 1),(V[0]+V[1])/2
            for k in o['kids']:
                r=rec(k,T2)
                if r is not None:return r
        return rec(s.curac,np.eye(4)) if s.curac else None
    def xf(s,o):
        T=np.eye(4); T[:3,:3]=o['rot'].T; T[:3,3]=o['loc']; return T
    # ---------- model recursion.   M maps this model's FG space -> aircraft FG space
    AC2FG=np.array([[1,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1.]])
    FG2T=np.array([[0,1,0,0],[0,0,1,0],[1,0,0,0],[0,0,0,1.]])
    def model(s,path,M,chain,overlay=None,depth=0,name=None):
        for rx in s.cfg.get('skip',[]):
            if re.search(rx,path): return
        if depth>9: return
        if path.lower().endswith('.ac'):
            s.curac=None; mats,r=s.ac(path); s.walk(r,np.eye(4),M,mats,path,{},chain,[]); return
        root=s.load(path)
        if overlay is not None:
            for q in overlay:
                ex=root.find(q.tag)
                if ex is None: root.append(q)
                else:
                    for c in q:
                        o=ex.find(c.tag)
                        if o is not None: ex.remove(o)
                        ex.append(c)
        par={c:p for p in root.iter() for c in p}
        base=os.path.dirname(path)
        O=root.find('offsets'); M=M@s.offs(O,root,par)
        MT=s.FG2T@M@np.eye(4)   # model fg -> three aircraft space
        pe=root.find('path'); acroot=None; mats=[]
        if pe is not None and pe.text:
            f=s.resolve(pe.text,base)
            if f and f.lower().endswith('.ac'): mats,acroot=s.ac(f)
            elif f: s.model(f,M,chain,None,depth+1)
            acf=f
        s.curac=acroot
        by={}; whole=[]; order=0
        for a in root.findall('animation'):
            t=s.text(a.find('type'),root,par) if a.find('type') is not None else None
            if t is None and a.find('condition') is not None: 
                ET.SubElement(a,'type').text='select'; 
            op=s.mkanim(a,MT,root,par)
            names=[s.text(o,root,par) for o in a.findall('object-name')]
            nm=s.text(a.find('name'),root,par) if a.find('name') is not None else None
            if nm and names:                      # a named animation is a group other animations can move
                for n in names:
                    if n!=nm: by.setdefault(n,[]).append(('grp',nm))
            if op is None: continue
            if not names: whole.append(op)
            for n in names: by.setdefault(n,[]).append(op)
        def flat(n,seen=()):
            r=[]
            for q in by.get(n,[]):
                if isinstance(q,tuple): r+=flat(q[1],seen+(n,)) if q[1] not in seen else []
                else: r.append(q)
            return r
        by={n:flat(n) for n in list(by)}
        ch=chain+whole
        if acroot is not None: s.walk(acroot,np.eye(4),M,mats,acf,by,ch,[])
        for m in root.findall('model'):
            p=m.find('path')
            if p is None: continue
            f=s.resolve(s.text(p,root,par) or '',base)
            ce=m.find('condition')
            c2=list(ch)
            if ce is not None:
                q=s.fold(s.cond(ce,root,par))
                if q is False: continue
                if q is not True: c2.append(dict(t='sel',c=q))
            if not f: continue
            nm=s.text(m.find('name'),root,par) if m.find('name') is not None else None
            if nm in by: c2+=by[nm]
            ov=m.find('overlay')
            if ov is not None:
                for q in ov.iter():
                    if q.get('alias'):
                        q.text=s.text(q,root,par); q.attrib.pop('alias')
            s.model(f,M@s.offs(m.find('offsets'),root,par),c2,ov,depth+1,nm)
    def offs(s,O,root,par):
        T=np.eye(4)
        if O is None: return T
        d={c.tag:fnum(s.text(c,root,par)) for c in O if c.tag.endswith(('-m','-deg'))}
        T[:3,3]=[d.get('x-m',0),d.get('y-m',0),d.get('z-m',0)]
        p,r,h=[math.radians(d.get(k+'-deg',0)) for k in('pitch','roll','heading')]
        Ry=np.array([[math.cos(p),0,math.sin(p)],[0,1,0],[-math.sin(p),0,math.cos(p)]])
        Rx=np.array([[1,0,0],[0,math.cos(r),-math.sin(r)],[0,math.sin(r),math.cos(r)]])
        Rz=np.array([[math.cos(h),-math.sin(h),0],[math.sin(h),math.cos(h),0],[0,0,1]])
        T[:3,:3]=Rz@Ry@Rx if s.cfg.get('hpr',1) else Rx@Ry@Rz
        return T
    def walk(s,o,T,M,mats,acf,by,chain,names):
        T=T@s.xf(o); n=o['name']; ch=chain+by.get(n,[])
        for rx in s.cfg.get('skipobj',[]):
            if re.fullmatch(rx,n): return
        if o['V'] is not None and o['S'] and len(o['V']): s.mesh(o,T,M,mats,acf,ch)
        for k in o['kids']: s.walk(k,T,M,mats,acf,by,ch,names)
    def mesh(s,o,T,M,mats,acf,ch):
        for c in ch:
            if c['t']=='sel' and c['c'] is False: return
        W=s.FG2T@M@s.AC2FG@T; V=(W[:3,:3]@o['V'].T).T+W[:3,3]
        flip=np.linalg.det(W[:3,:3])<0
        grp={}
        for fl,m,R in o['S']:
            if (fl&15)!=0 or len(R)<3: continue
            grp.setdefault((m,bool(fl&0x20)),[]).append((bool(fl&0x10),R))
        cc=math.cos(math.radians(min(o['crease'],180)))
        for (m,two),S in grp.items():
            FN=[]; vf={}
            for si,(sm,R) in enumerate(S):
                P=V[[r[0] for r in R]]; nn=np.zeros(3)
                for j in range(1,len(R)-1): nn+=np.cross(P[j]-P[0],P[j+1]-P[0])
                l=np.linalg.norm(nn); FN.append((nn/l if l>1e-14 else np.array([0,1.,0]),l))
                if sm:
                    for r in R: vf.setdefault(r[0],[]).append(si)
            pos=[];nor=[];uv=[];idx=[]; cache={}
            for si,(sm,R) in enumerate(S):
                n0,l0=FN[si]; ii=[]
                if l0<1e-13: continue
                for r in R:
                    if sm:
                        N=np.zeros(3)
                        for q in vf[r[0]]:
                            if FN[q][0]@n0>=cc-1e-6: N+=FN[q][0]*FN[q][1]
                        l=np.linalg.norm(N); N=N/l if l>0 else n0
                    else: N=n0
                    k=(r[0],round(r[1],5),round(r[2],5),tuple(np.round(N,2)))
                    j=cache.get(k)
                    if j is None:
                        j=cache[k]=len(pos); pos.append(V[r[0]]); nor.append(N); uv.append((r[1]*o['rep'][0]+o['off'][0],r[2]*o['rep'][1]+o['off'][1]))
                    ii.append(j)
                for t in s.tri(R,V,n0): 
                    a,b,c=ii[t[0]],ii[t[1]],ii[t[2]]
                    if a!=b and b!=c and a!=c: idx+= [a,c,b] if flip else [a,b,c]
            if not idx: continue
            mt=mats[m] if m<len(mats) else mats[0]
            tex=None
            if o['tex']:
                tex=s.resolve(o['tex'],os.path.dirname(acf)) or s.resolve(os.path.basename(o['tex']),os.path.dirname(acf)) or s.anywhere(o['tex'])
                for rx,real in s.cfg.get('texmap',{}).items():
                    if re.fullmatch(rx,os.path.basename(o['tex'])): tex=os.path.join(s.cfg['root'],real)
            ops=[c['i'] for c in ch if c['t']=='op']; sels=[c['c'] for c in ch if c['t']=='sel']
            u=[]; [u.append(q) for q in sels if q not in u]
            s.items.append(dict(name=o['name'],ops=ops,sel=u,tex=tex,mat=mt,two=two,pos=np.array(pos),nor=np.array(nor),uv=np.array(uv),idx=np.array(idx),src=os.path.relpath(acf,s.cfg['root'])))
    def tri(s,R,V,n):
        k=len(R)
        if k==3: return [(0,1,2)]
        P=V[[r[0] for r in R]]
        ax=int(np.argmax(np.abs(n))); u,v=[(1,2),(2,0),(0,1)][ax]; sg=1 if n[ax]>0 else -1
        Q=np.stack([P[:,u],P[:,v]],1)*[1,sg]
        cr=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        cv=[cr(Q[i-1],Q[i],Q[(i+1)%k]) for i in range(k)]
        if min(cv)>=-1e-12: return [(0,j,j+1) for j in range(1,k-1)]
        I=list(range(k)); out=[]; g=0
        while len(I)>3 and g<5000:
            g+=1; ok=False
            for j in range(len(I)):
                a,b,c=I[j-1],I[j],I[(j+1)%len(I)]
                if cr(Q[a],Q[b],Q[c])<=1e-14: continue
                if any(cr(Q[a],Q[b],Q[p])>=0 and cr(Q[b],Q[c],Q[p])>=0 and cr(Q[c],Q[a],Q[p])>=0 for p in I if p not in(a,b,c)): continue
                out.append((a,b,c)); I.pop(j); ok=True; break
            if not ok: break
        out+=[(I[0],I[j],I[j+1]) for j in range(1,len(I)-1)]
        return out
    def anywhere(s,n):
        if not hasattr(s,'_ix'):
            s._ix={}
            for d,_,fs in os.walk(s.cfg['root']):
                if '.git' in d: continue
                for f in fs: s._ix.setdefault(f.lower(),[]).append(os.path.join(d,f))
        c=s._ix.get(os.path.basename(n).lower()); return min(c,key=len) if c else None
    # ---------- output
    def write(s,out,texdir,maxtex=2048):
        os.makedirs(os.path.dirname(out),exist_ok=True); os.makedirs(texdir,exist_ok=True)
        for it in s.items: it['tag']=s.cfg['tag'](it) if s.cfg.get('tag') else ''
        key=lambda it: json.dumps([it['ops'],it['sel'],it['tex'],it['two'],it['mat'],it['tag']],sort_keys=True)
        G={}
        for it in s.items: G.setdefault(key(it),[]).append(it)
        blob=bytearray(); groups=[]; texs={}; used=set()
        for its in G.values():
            a=its[0]; pos=np.concatenate([i['pos'] for i in its]).astype('<f4'); nor=np.clip(np.round(np.concatenate([i['nor'] for i in its])*127),-127,127).astype('i1'); nor=np.concatenate([nor,np.zeros((len(nor),1),'i1')],1)
            uv=np.concatenate([i['uv'] for i in its]).astype('<f4'); off=0; ix=[]
            for i in its: ix.append(i['idx']+off); off+=len(i['pos'])
            ix=np.concatenate(ix).astype('<u4' if off>65535 else '<u2')
            def put(b):
                while len(blob)%4: blob.append(0)
                p=len(blob); blob.extend(b); return p
            t=None
            if a['tex']:
                t=texs.get(a['tex'])
                if t is None:
                    im=openimg(a['tex']); alpha=im.mode in('RGBA','LA','P'); im=im.convert('RGBA' if alpha else 'RGB')
                    if alpha and im.getextrema()[3][0]>250: im=im.convert('RGB'); alpha=False
                    mx=s.cfg.get('texmax',{}).get(os.path.basename(a['tex']),maxtex)
                    if max(im.size)>mx: k=mx/max(im.size); im=im.resize((max(1,round(im.width*k)),max(1,round(im.height*k))),Image.LANCZOS)
                    b=os.path.splitext(os.path.basename(a['tex']))[0]; b=re.sub(r'\W','_',b); 
                    while b in used: b+='_'
                    used.add(b); im.save(os.path.join(texdir,b+'.webp'),quality=88,method=4); cut=False
                    if alpha:
                        h=im.getchannel('A').histogram(); tot=sum(h); mid=sum(h[16:240])/tot; cut=mid<0.04
                    t=texs[a['tex']]=dict(f=b+'.webp',a=alpha,cut=cut)
            groups.append(dict(n=sorted({i['name'] for i in its})[:60],src=a['src'],ops=a['ops'],sel=a['sel'],tex=t,two=a['two'],m={k:np.round(v,3).tolist() for k,v in a['mat'].items()},tag=a['tag'],v=len(pos),i=len(ix),u32=ix.dtype.itemsize==4,P=put(pos.tobytes()),N=put(nor.tobytes()),U=put(uv.tobytes()),I=put(ix.tobytes()),bb=[pos.min(0).round(3).tolist(),pos.max(0).round(3).tolist()]))
        usedops={o for g in groups for o in g['ops']}; rem={o:k for k,o in enumerate(sorted(usedops))}
        for g in groups: g['ops']=[rem[o] for o in g['ops']]
        an=[s.anims[o] for o in sorted(usedops)]
        P=set(); 
        def coll(x):
            if isinstance(x,list):
                if len(x)==2 and x[0]=='p': P.add(x[1])
                else: [coll(q) for q in x]
        for a in an: P.add(a.get('p')); coll(a.get('e')); coll(a.get('c'))
        for g in groups: coll(g['sel'])
        json.dump(dict(groups=groups,anims=an,props=sorted(x for x in P if x)),open(out+'.json','w'),separators=(',',':')); open(out+'.bin','wb').write(blob)
        print(out,'groups',len(groups),'anims',len(an),'verts',sum(g['v'] for g in groups),'tris',sum(g['i'] for g in groups)//3,'bin',len(blob)//1024,'KB tex',len(texs)); print('missing',sorted(s.missing)[:30])
        return P
