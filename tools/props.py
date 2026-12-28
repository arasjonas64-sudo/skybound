# which model parts a property moves: python3 tools/props.py id regex
import json,re,sys
m=json.load(open(sys.path[0]+f'/../assets/aircraft/{sys.argv[1]}/model.json')); rx=re.compile(sys.argv[2]); d={}
use={}
for g in m['groups']:
    for k in ('ops','sel'):
        for a in g[k]:
            if isinstance(a,int): use.setdefault(a,[]).append(g)
def props(o,s):
    if isinstance(o,list):
        if len(o)==2 and o[0]=='p' and isinstance(o[1],str): s.add(o[1])
        for x in o: props(x,s)
    elif isinstance(o,dict):
        for a,x in o.items():
            if a=='p' and isinstance(x,str): s.add(x)
            props(x,s)
for i,a in enumerate(m['anims']):
    s=set(); props(a,s)
    for p in s:
        if rx.search(p): d.setdefault(p,{}).setdefault((a['t'],json.dumps([a.get('f'),a.get('o'),(a.get('tb') or [''])[0],(a.get('tb') or [''])[-1]] if a['t'] in('rot','tr','scale') else (a.get('c') or a.get('cond') or ''))[:110]),[]).extend(g['n'][0] for g in use.get(i,[]))
for p in sorted(d):
    print(p)
    for k,n in list(d[p].items())[:5]: print('   ',k[0],k[1],' <',','.join(sorted(set(n)))[:90])
