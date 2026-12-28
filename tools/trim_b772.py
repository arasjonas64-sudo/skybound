"""777: the game draws its own displays and light glows, so the model's own overlays for them are left out. usage: python3 trim_b772.py"""
import json,re
f='/home/user/skybound/assets/aircraft/b772/model.json'; J=json.load(open(f)); n=len(J['groups'])
ov=re.compile(r'Instruments/(PFD|ND|UEICAS)/'); lt=re.compile(r'spot$|flare$|^(Beacon|Strobe)\d|flash$|^navlights$|greennav|rednav|^cabinlighting$|^redlight$')
J['groups']=[g for g in J['groups'] if not (ov.search(g['src']) and not all(re.search('Bezel',x) for x in g['n'])) and not all(lt.search(x) for x in g['n'])]
for g in J['groups']:
    if g['n'][0] in ('Lfan','Rfan'): g['sel']=[] # the fan stays visible at any speed
json.dump(J,open(f,'w'),separators=(',',':')); print(n,'->',len(J['groups']))
# the knobs are pink in the model file: light grey as in the real aircraft; panels a little less brown
from PIL import Image, ImageEnhance
import os
J=json.load(open(f)); k=0
for g in J['groups']:
    r=g['m']['rgb']
    if r[0]>.95 and .7<r[1]<.82 and r[2]<.72: g['m']['rgb']=[.74,.72,.68]; k+=1
json.dump(J,open(f,'w'),separators=(',',':')); print('grey knobs',k)
D=os.path.dirname(f)+'/tex/'
for t in ['CockpitMat','APpanel_1','APpanel_1_']:
    p=D+t+'.webp'; im=Image.open(p); w=im.convert('RGB').resize((1,1),Image.BOX).getpixel((0,0))
    if w[0]-w[2]>20: q=ImageEnhance.Color(im.convert('RGB')).enhance(.55); q=q if im.mode=='RGB' else Image.merge('RGBA',(*q.split(),im.getchannel('A'))); q.save(p,quality=90); print(t,w)
