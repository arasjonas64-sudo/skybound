"""apt.dat (X-Plane gateway data shipped with FlightGear, GPL) -> assets/airports/ICAO.json"""
import json,sys,math
from geo import *
def build(A):
    P=proj(A); kx,ky=scale(A); L=[l.split() for l in open(S+'work/apts2.dat',encoding='latin-1').read().replace('\r','').split('\n')]
    i0=next(i for i,l in enumerate(L) if l and l[0]=='1' and l[4]==A); i1=next((i for i in range(i0+1,len(L)) if L[i] and L[i][0]=='1'),len(L)); L=L[i0:i1]
    r=lambda p:[round(p[0],2),round(p[1],2)]
    o=dict(icao=A,lat=AP[A]['lat'],lon=AP[A]['lon'],elevFt=AP[A]['elev'],kx=round(kx,3),ky=round(ky,3),runways=[],pave=[],lines=[],lights=[],signs=[],papi=[],stands=[],wind=[],freq=[],nodes=[],edges=[],vehicles=[])
    nid={}; i=0
    def nodes(i):
        """parse node list -> list of contours [{pts:[(x,z)],codes:[(line,light)] per segment, closed}]"""
        cs=[]; cur=[]
        while i<len(L) and L[i] and L[i][0] in('111','112','113','114','115','116'):
            l=L[i]; c=l[0]; p=P(float(l[1]),float(l[2])); b=None; k=3
            if c in('112','114','116'): b=P(float(l[3]),float(l[4])); k=5
            cd=[int(x) for x in l[k:] if x.lstrip('-').isdigit()]
            ln=[x for x in cd if x<100]; lt=[x for x in cd if x>100]
            cur.append((p,b,ln[0] if ln else 0,lt[0] if lt else 0))
            if c in('113','114','115','116'): cs.append((cur,c in('113','114'))); cur=[]
            i+=1
        out=[]
        for ns,closed in cs:
            pts=[ns[0][0]]; codes=[]; n=len(ns); m=n if closed else n-1
            for j in range(m):
                a=ns[j]; b=ns[(j+1)%n]; p0,p3=a[0],b[0]
                c1=a[1]; c2=(2*p3[0]-b[1][0],2*p3[1]-b[1][1]) if b[1] else None
                d=math.dist(p0,p3)
                if d<0.01: continue
                if c1 and c1!=p0 or c2 and c2!=p3:
                    c1=c1 or p0; c2=c2 or p3; seg=max(2,min(14,int((math.dist(p0,c1)+math.dist(c1,c2)+math.dist(c2,p3))/6)+2))
                    quad=(a[1] is None) or (b[1] is None)
                    if quad:
                        q=a[1] if a[1] else c2
                        f=lambda t:tuple((1-t)**2*p0[k]+2*t*(1-t)*q[k]+t*t*p3[k] for k in(0,1))
                    else: f=lambda t:tuple((1-t)**3*p0[k]+3*t*(1-t)**2*c1[k]+3*t*t*(1-t)*c2[k]+t**3*p3[k] for k in(0,1))
                    for s in range(1,seg+1): pts.append(f(s/seg)); codes.append((a[2],a[3]))
                else: pts.append(p3); codes.append((a[2],a[3]))
            out.append((pts,codes,closed))
        return i,out
    def emit(cs):
        for pts,codes,closed in cs:
            for w,dst in((0,o['lines']),(1,o['lights'])):
                j=0
                while j<len(codes):
                    k=codes[j][w]; e=j
                    while e<len(codes) and codes[e][w]==k: e+=1
                    if k: dst.append(dict(c=k,p=[v for q in pts[j:e+1] for v in r(q)]))
                    j=e
    while i<len(L):
        l=L[i]
        if not l: i+=1; continue
        c=l[0]
        if c=='1': o['name']=' '.join(l[5:])
        elif c=='100':
            e=[]
            for k in(8,17): e.append(dict(id=l[k].lstrip('H'),p=r(P(float(l[k+1]),float(l[k+2]))),disp=float(l[k+3]),over=float(l[k+4]),mark=int(l[k+5]),app=int(l[k+6]),tdz=int(l[k+7]),reil=int(l[k+8])))
            a,b=e; h=math.degrees(math.atan2(b['p'][0]-a['p'][0],-(b['p'][1]-a['p'][1])))%360; a['hdg']=round(h,2); b['hdg']=round((h+180)%360,2)
            o['runways'].append(dict(w=float(l[1]),surf=int(l[2]),sh=int(l[3]),cl=int(l[5]),edge=int(l[6]),len=round(math.dist(a['p'],b['p']),1),ends=e))
        elif c in('110','130'):
            i,cs=nodes(i+1)
            if c=='110': o['pave'].append(dict(s=int(l[1]),r=[[v for q in (x[0][:-1] if x[2] else x[0]) for v in r(q)] for x in cs])); emit(cs)
            else: o['bound']=[[v for q in x[0] for v in r(q)] for x in cs]
            continue
        elif c=='120': i,cs=nodes(i+1); emit(cs); continue
        elif c=='14': o['tower']=r(P(float(l[1]),float(l[2])))+[float(l[3])]
        elif c=='19': o['wind'].append(r(P(float(l[1]),float(l[2]))))
        elif c=='20': o['signs'].append(r(P(float(l[1]),float(l[2])))+[float(l[3]),int(l[5]),' '.join(l[6:])])
        elif c=='21': o['papi'].append(r(P(float(l[1]),float(l[2])))+[int(l[3]),float(l[4]),float(l[5]),l[6] if len(l)>6 else ''])
        elif c in('1050','1052','1053','1054','1055','1056'): o['freq'].append([int(c),round(int(l[1])/1000,3),' '.join(l[2:])])
        elif c=='1300': o['stands'].append(dict(p=r(P(float(l[1]),float(l[2]))),h=float(l[3])%360,k=l[4],t=l[5],n=' '.join(l[6:])))
        elif c=='1301': o['stands'][-1].update(sz=l[1],op=l[2] if len(l)>2 else '',al=l[3:])
        elif c=='1201': nid[l[4]]=len(o['nodes']); o['nodes'].append(r(P(float(l[1]),float(l[2])))+[l[3]])
        elif c in('1202',): o['edges'].append([nid[l[1]],nid[l[2]],l[3]=='oneway',l[4],' '.join(l[5:])]) if l[1] in nid and l[2] in nid else None
        elif c=='1400': o['vehicles'].append(r(P(float(l[1]),float(l[2])))+[float(l[3]),l[4]])
        i+=1
    json.dump(o,open(f'../assets/airports/{A}.json','w'),separators=(',',':'))
    from collections import Counter
    print(A,o['name'],[(x['ends'][0]['id'],x['ends'][1]['id'],x['len'],x['w'],x['ends'][0]['hdg']) for x in o['runways']],'pave',len(o['pave']),'lines',Counter(x['c'] for x in o['lines']),'lights',Counter(x['c'] for x in o['lights']),'stands',Counter((x['k'],x.get('sz')) for x in o['stands']),'edges',len(o['edges']),Counter(e[3] for e in o['edges']), sorted(set(e[4] for e in o['edges']))[:60])
for a in sys.argv[1:]: build(a)
