import sys; sys.path.insert(0,'.')
from fgconvert import *
D='/tmp/claude-0/s/625749074627/scratchpad/dl/fgdata/'; O='/home/user/skybound/assets/aircraft/traffic/'
os.makedirs(O,exist_ok=True)
T={'b738':('738','738-main.xml','KLM SAS Norwegian Transavia Ryanair LOT SmartWings Tuifly TurkishAirlines AirEuropa AmericanAirlines UnitedAirlines Delta FlyDubai ANA JAL Qantas VirginAustralia SilkAir AlaskaAirlines'.split()),
'a223':('220','223-main.xml','AirBaltic Swiss Delta'.split()),'a320':('A320','A320-main.xml','SAS EasyJet Lufthansa WizzAir AirFrance BritishAirways Iberia Vueling Swiss Finnair Aegean AustrianAirlines Alitalia AerLingus JetBlue Delta American Brussels Jetstar AlaskaAirlines AirAsia'.split()),
'a321':('A321','A321-main.xml','AirFrance Lufthansa JetBlue Wizz BritishAirways American Hawaiian'.split()),'e190':('E90','E90-main.xml','KLM LOT JetBlue Helvetic Hop Alitalia'.split()),
'cr9':('CR9','CR9-main.xml','Scandinavian LufthansaCityline DeltaConnection'.split()),'dh4':('DH4','DH4-main.xml','AirBaltic LOT Austrian Luxair Wideroe'.split()),
'a332':('A332','A332-main.xml','KLM AirFrance Delta Turkish Qantas Hawaiian'.split()),'b77w':('777','77W-main.xml','KLM BritishAirways AirFrance Emirates Swiss American UnitedAirlines ANA JAL SingaporeAirlines CathayPacific TurkishAirlines'.split()),'b789':('787','789-main.xml','KLM BritishAirways VirginAtlantic UnitedAirlines Qantas ANA JAL Scoot'.split()),
'b744':('747','744-main.xml','BritishAirways Lufthansa KLM'.split()),'a359':('A350','359-main.xml','SAS Finnair Qatar Singapore Delta'.split()),'a388':('A380','388-main.xml','Emirates Lufthansa BritishAirways AirFrance Qantas SingaporeAirlines'.split()),
'at76':('AT7','AT7-main.xml','ScandinavianAirlines Hop AirCorsica LoganAir AirCaraibes VirginAustralia'.split()),'c172':('c172','c172-default.xml',['default']),'c182':('c182','x',['default']),'pa28':('pa-28','x',['default'])}
out={}
def bake(k):
    d,x,liv=T[k]; r=D+'AI/Aircraft/'+d
    f=r+'/'+x
    if not os.path.exists(f): f=[r+'/'+q for q in sorted(os.listdir(r)) if q.endswith('default.xml') or q.endswith('.xml')][0]
    c=Conv(dict(root=r,fgdata=D,roots=[('AI/',D+'AI/'),('Aircraft/',D+'Aircraft/')],skip=[r'[Ll]ights?/',r'[Ll]ight.*xml',r'contrail'],static={})); c.model(f,np.eye(4),[])
    tex=None; P=[];N=[];U=[];I=[];off=0
    from collections import Counter
    n=Counter(i['tex'] for i in c.items); main=n.most_common(1)[0][0]
    for i in c.items:
        if re.search(r'(blur|disc|disk|fast|[Ll]ight|halo|strobe|beacon)',i['name']): continue
        P.append(i['pos']);N.append(i['nor']);U.append(i['uv']);I.append(i['idx']+off);off+=len(i['pos'])
    P,N,U,I=map(np.concatenate,(P,N,U,I)); b=bytearray(); g={}
    lo,hi=P.min(0),P.max(0); 
    for nm,a in(('P',P.astype('<f4')),('N',np.concatenate([np.clip(np.round(N*127),-127,127),np.zeros((len(N),1))],1).astype('i1')),('U',U.astype('<f4')),('I',I.astype('<u4'))): g[nm]=len(b); b.extend(a.tobytes())
    open(O+k+'.bin','wb').write(b); g.update(v=len(P),i=len(I),lo=lo.round(2).tolist(),hi=hi.round(2).tolist(),liv=[])
    mn=os.path.basename(main) if main else Counter(re.findall(r'^texture "(.*?)"','\n'.join(open(a,encoding='latin-1').read() for a in c.accache),re.M)).most_common(1)[0][0].split('/')[-1]
    dirs={x.lower():os.path.join(r,'Textures',x) for x in os.listdir(r+'/Textures')} if os.path.isdir(r+'/Textures') else {}
    for l in liv:
        xs=[q for q in os.listdir(r) if q.lower().endswith('-'+l.lower()+'.xml') and (k not in ('b77w','a359','b789','b744') or q.startswith({'b77w':'77W','a359':'359','b789':'789','b744':'744'}[k]))]
        if not xs: print('   no',k,l)
        t=None
        if xs:
            m=re.search(r'<texture-path>(.*?)</texture-path>',open(r+'/'+xs[0],encoding='latin-1').read())
            if m:
                p=os.path.join(r,m.group(1)) ; t=[os.path.join(p,q) for q in os.listdir(p) if q.lower()==mn.lower()] if os.path.isdir(p) else None; t=t and t[0]
        t=t or main
        if not t:
            c2=[os.path.join(a,q) for a,_,fs in os.walk(r) for q in fs if q.lower()==mn.lower()]; t=sorted(c2,key=len)[0]
        im=Image.open(t).convert('RGB'); im=im.resize((1024,round(1024*im.height/im.width)),Image.LANCZOS) if im.width>1024 else im; im.save(O+f'{k}_{l}.webp',quality=86); g['liv'].append(l)
    print(k,g['v'],g['i']//3,lo.round(1),hi.round(1),n.most_common(3)); return g
def veh(k,f):
    c=Conv(dict(root=D,fgdata=D,roots=[],static={})); c.model(D+f,np.eye(4),[]); T[k]=None; return c
if __name__=='__main__':
    if sys.argv[1:2]==['add']:   # only paint that is not there yet
        out=json.load(open(O+'index.json'))
        for k in T:
            old=out[k]['liv'] if k in out else []; new=[l for l in T[k][2] if l not in old]
            if not new: continue
            T[k]=(T[k][0],T[k][1],new); g=bake(k); g['liv']=old+g['liv']; out[k]=g
        json.dump(out,open(O+'index.json','w')); sys.exit()
    L=sys.argv[1:] or list(T)
    if sys.argv[1:]: out=json.load(open(O+'index.json')) if os.path.exists(O+'index.json') else {}
    for k in L:
        try: out[k]=bake(k)
        except Exception as e: import traceback; traceback.print_exc()
    json.dump(out if not sys.argv[1:] else {k:out[k] for k in L},open(O+('index.json' if not sys.argv[1:] else 'part_'+L[0]+'.json'),'w'))
