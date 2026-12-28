import sys,re; sys.path.insert(0,'.')
from fgconvert import *
D='/tmp/claude-0/s/625749074627/scratchpad/dl/'
c=Conv(dict(root=D+'c172p',fgdata=D+'fgdata',roots=[('Aircraft/c172p/',D+'c172p/'),('Aircraft/',D+'fgdata/Aircraft/')],
 skip=[r'Effects/(damage|pontoon|bushkit|skis|exhaust|tyre|prop)',r'c172sp',r'fg1000',r'smoke',r'marker',r'control-lock',r'garmin196'],
 skipobj=[r'.*-fg1000',r'BaggageDoorHotSpot',r'.*[Hh]ot[sS]pot.*',r'TieDown.*',r'CowlPlugs|PropellerCowlPlugs|.*[Cc]hock.*|PitotCover.*'],
 static={r'sim/model/variant':0,r'.*glass':0,r'sim/multiplay/generic/int\[(6|7|8|10|11|15|18|19|3)\]':0,r'sim/multiplay/generic/bool\[1\]':0,r'.*hotspots.*':0,r'.*securing.*':0,r'.*water-rudder.*':0,r'.*tiedown.*':0}))
c.model(D+'c172p/Models/c172p.xml',np.eye(4),[])
P=c.write('/home/user/skybound/assets/aircraft/c172/model','/home/user/skybound/assets/aircraft/c172/tex')
print('\n'.join(sorted(x for x in P if x)))
from collections import Counter
k=Counter()
for i in c.items: k[i['src']]+=len(i['idx'])//3
print(k.most_common(60))
