import sys; sys.path.insert(0,'.')
from fgconvert import *
D='/tmp/claude-0/s/625749074627/scratchpad/dl/'
SK=[r'[Pp]ilot/',r'Human',r'marker',r'[Ss]moke',r'[Tt]yre',r'contrail',r'[Ee]ffects?/(damage|pontoon|bushkit|skis|exhaust|prop)',r'[Pp]ushback',r'light-cone',r'walker',r'[Rr]ain',r'[Ww]ake',r'shadow.xml',r'procedural_light',r'strobe_light',r'light-?(cone|halo)']
CF={
'c172':dict(dir='c172p',xml='Models/c172p.xml',skip=[r'c172sp',r'fg1000',r'control-lock',r'garmin196',r'towbar',r'Human'],skipobj=[r'.*-fg1000',r'.*[Hh]ot[sS]pot.*',r'TieDown.*',r'CowlPlugs|PropellerCowlPlugs|.*[Cc]hock.*|PitotCover.*'],
 static={r'sim/model/variant':0,r'.*glass':0,r'sim/multiplay/generic/int\[(6|7|8|10|11|15|18|19|3)\]':0,r'sim/multiplay/generic/bool\[1\]':0,r'.*hotspots.*':0,r'.*securing.*':0,r'.*water-rudder.*':0,r'.*tiedown.*':0,r'controls/circuit-breakers/.*':1,r'.*nav-lights/(left|right)-damaged':0,r'.*garmin196-visible':0,r'.*immat.*':0,r'.*show-dip-stick':0,r'.*rembrandt.*':0,r'.*fairing\d':1,r'.*towbar.*':0,r'sim/walker/.*':0,r'.*door-positions.*':0,r'.*fuel-cap':0,r'.*kap140/(roll|pitch)-axis-fail|.*bad-condition':0}),
'sr22':dict(dir='Cirrus-SR22',xml='Models/sr22.xml'),
'seneca':dict(dir='SenecaII',xml='Models/SenecaII.xml'),
'pc12':dict(dir='PC-12',xml='Models/pc12.xml'),
'bravo':dict(dir='Citation-Bravo',xml='Models/Bravo.xml'),
'a388':dict(dir='A380-omega',xml='Models/A380.xml'),
'cub':dict(dir='J3Cub',xml='Models/J3Cub.xml',skip=[r'garmin196',r'securing',r'[Ff]loats?',r'skis?',r'retardant',r'[Bb]anner',r'PA-18',r'packages',r'tiedown',r'[Rr]ifle',r'chock',r'rbf']),
'spit':dict(dir='Spitfire',xml='Models/spitfireV_model.xml',skip=[r'smoke',r'blackout',r'submodel']),
'b190':dict(dir='b1900d',xml='Models/B1900D.xml',skip=[r'YSM',r'shadow'],skipobj=[r'LightCone.*']),
'dhc6':dict(dir='dhc6',xml='Models/DHC6.xml',skip=[r'floats',r'shadow',r'ground-services',r'[Cc]ircuit-breakers',r'Skis?/',r'chocks',r'rbf',r'pitot_cover',r'tiedown'],skipobj=[r'.*light-plate.*',r'light-volume.*',r'.*tiedown.*',r'.*chock.*']),
'a320':dict(dir='A320-family',xml='Models/A320neo-CFM.xml',skip=[r'groundservices',r'[Jj]etway',r'[Cc]hocks',r'[Cc]ones',r'hoskosh',r'Vehicle'],skipobj=[r'ULD.*',r'Static-Elements.*',r'hud_.*',r'[Hh]eadset.*',r'EFB_.*'],texmap={r'Fuse.Main\.png':'Models/Liveries/CFM-NEO/4k/SAS-fuselage.png',r'engine.leap.*\.png':'Models/Liveries/CFM-NEO/2k/SAS-engine.png'},texmax={'SAS-fuselage.png':4096}),
'b788':dict(dir='787-8',xml='Models/787-8.xml',skip=[r'fog',r'[Gg]round',r'EFB',r'/hud',r'RAT',r'Instruments/(pfd|mfd|eicas|cdu|elec|hyd|pneu|heat|fuel|doors|cam|gear|chk|fp|fctl|air)']),
'b772':dict(dir='777',xml='Models/777-200ER.xml',skip=[r'[Gg]round',r'services',r'OHpanel',r'CDU',r'tcas',r'radio',r'MidSidePanel',r'Pushback',r'Autopush',r'EFB',r'chocks?']),
'b744':dict(dir='747-400',xml='Models/747-400.xml',skip=[r'[Gg]round',r'services',r'[Ll]ight[Vv]ol',r'light-logo'],skipobj=[r'LightVol.*'],texmap={r'BOE\.png':'Models/Liveries/KLM.png'}),
'conc':dict(dir='Concorde',xml='Models/Concorde_ba.xml',skip=[r'crew',r'effects']),
'f16':dict(dir='f16',xml='Models/F-16.xml',skip=[r'Armament',r'weapon',r'[Cc]hock',r'pilot_external',r'[Ss]tores/',r'Kneeboard',r'pylon',r'ground',r'Ground',r'dragchute',r'hud\.xml',r'Avionics/CDU']),
'b738':dict(dir='737-800',xml='Models/738.xml'),
}
ARM=[r'[Aa]rmament',r'[Ww]eapon',r'[Cc]hock',r'[Ss]tores?/',r'[Pp]ylon',r'ground',r'Ground',r'[Mm]issile',r'[Bb]omb',r'dragchute',r'parachute',r'submodel',r'[Rr]ocket',r'[Tt]racer',r'gunsmoke',r'trailer',r'GPU',r'walker',r'[Ll]adder',r'tanker',r'AIM-|AGM|MK-8|GBU|R-60|R-27|rb-?\d']
CF.update({
'f15':dict(dir='F-15',xml='Models/F-15C.xml',skip=ARM+[r'pilot',r'hud',r'HUD',r'[Ff]lame'],skipobj=[r'.*halo.*',r'RBT.*']),
'f14':dict(dir='f-14b',xml='Models/f-14b.xml',skip=ARM+[r'[Ff]lame']),
'a10':dict(dir='A-10',xml='Models/A-10-model.xml',skip=ARM+[r'pilot']),
'mig21':dict(dir='MiG-21bis',xml='Models/MiG-21bis.xml',skip=ARM),
'sr71':dict(dir='SR71-BlackBird',xml='Models/Blackbird-SR71A.xml',skip=ARM+[r'pilote',r'brake_chute']),
'b2':dict(dir='B-2',xml='Models/b2-spirit.xml',skip=ARM),
'c130':dict(dir='c130',xml='Models/c130.xml',skip=ARM,roots=[('Aircraft/C130/',D+'c130/')]),
'c17':dict(dir='C-17',xml='Models/C-17.xml',skip=ARM+[r'payload',r'[Cc]argo/'],skipobj=[r'hudglas.*']),
'ja37':dict(dir='JA37',xml='Models/JA37Di-Viggen.xml',skip=ARM+[r'ext-power',r'[Ff]lame'],skipobj=[r'.*dropTank.*',r'.*halo.*',r'^hud$']),
'zlin':dict(dir='Zlin-50lx',xml='Models/z50lx.xml',skip=ARM),
'pitts':dict(dir='pittss1c',xml='Models/pittss1c.xml'),
'an225':dict(dir='An-225',xml='Models/AN-225-Mrija.xml',skip=ARM,roots=[('Aircraft/AN-225/',D+'An-225/'),('Aircraft/AN-225-Mrija/',D+'An-225/')]),
'beluga':dict(dir='A300-600ST',xml='Models/A300-600ST.xml',skip=ARM),
'santa':dict(dir='santa',xml='Models/santa.xml'),
'b17':dict(dir='B-17',xml='Models/b17.xml',skip=ARM+[r'blocpiston']),
'typhoon':dict(dir='eurofighter',xml='Models/Typhoon.xml',skip=ARM+[r'AIM',r'gbu',r'tank\d']),
'l39':dict(dir='l39',xml='Models/l39.xml',skip=ARM,skipobj=[r'nav_light_(green|red)']),
'v22':dict(dir='Osprey',xml='Models/MV-22.xml',skip=ARM,roots=[('Aircraft/V-22/',D+'Osprey/')]),
'connie':dict(dir='Lockheed1049',xml='Models/Lockheed1049_twa.xml',skip=ARM),
'xb70':dict(dir='rare_XB-70/XB-70-master',xml='Models/XB-70.xml',skip=ARM+[r'Chutes',r'Explosion',r'[Ff]lame'],roots=[('Aircraft/XB-70/',D+'rare_XB-70/XB-70-master/')]),
'yf23':dict(dir='rare_YF-23/YF-23-master',xml='Models/YF-23-model.xml',skip=ARM+[r'[Mm]arker'],roots=[('Aircraft/YF-23/',D+'rare_YF-23/YF-23-master/')]),
'shuttle':dict(dir='rare_SpaceShuttle/SpaceShuttle-master',xml='Models/SpaceShuttle.xml',skip=ARM+[r'srb',r'external',r'solid',r'ISS',r'Launchpad',r'Parachute',r'damage',r'PayloadBay',r'Artwork',r'cockpit',r'[Ll]ights/',r'et/',r'RHC',r'TailCone',r'boom',r'Thruster'],skipobj=[r'Bounding_box'],roots=[('Aircraft/SpaceShuttle/',D+'rare_SpaceShuttle/SpaceShuttle-master/')]),
})
def build(k):
    f=CF[k]; r=D+f['dir']
    c=Conv(dict(root=r,fgdata=D+'fgdata',roots=[('Aircraft/'+f['dir']+'/',r+'/')]+f.get('roots',[])+[('Aircraft/',D+'fgdata/Aircraft/')],skip=SK+f.get('skip',[]),skipobj=f.get('skipobj',[]),static={**f.get('static',{}),r'sim/multiplay/.*visible':0},texmap=f.get('texmap',{}),tag=f.get('tag'),texmax=f.get('texmax',{})))
    c.model(r+'/'+f['xml'],np.eye(4),[])
    o='/home/user/skybound/assets/aircraft/'+k
    import shutil; shutil.rmtree(o,ignore_errors=True)
    P=c.write(o+'/model',o+'/tex',f.get('maxtex',2048))
    from collections import Counter
    n=Counter()
    for i in c.items: n[i['src']]+=len(i['idx'])//3
    open('/tmp/claude-0/s/625749074627/scratchpad/work/props_'+k+'.txt','w').write('\n'.join(sorted(x for x in P if x)))
    print(k,sum(n.values()),n.most_common(8)); print('missing',list(c.missing)[:12])
if __name__=='__main__': [build(k) for k in sys.argv[1:]]
