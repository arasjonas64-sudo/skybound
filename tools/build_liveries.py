"""Airline paint for the player's aircraft, from the liveries that belong to the FlightGear models. usage: python3 -I build_liveries.py"""
import os,sys,json
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
D='/tmp/claude-0/s/625749074627/scratchpad/dl/'; A='/home/user/skybound/assets/aircraft/'
N='CFM-NEO/2k/CFM-LEAP-white.png'
L={
'a320':('A320-family/Models/Liveries/',2048,['SAS_fuselage.webp','SAS_engine.webp'],'SAS',[('ba','British Airways','CFM-NEO/4k/BAW-fuselage.png','CFM-NEO/2k/BAW-engine.png'),('lh','Lufthansa','PW-NEO/4k/DLH-fuselage.png',N),('swiss','Swiss','CFM/4k/SWR-fuselage.png',N),('austrian','Austrian','CFM/4k/AUA-fuselage.png',N),('qatar','Qatar Airways','IAE/4k/QTR-fuselage.png',N),('spirit','Spirit','PW-NEO/4k/NKS-fuselage.png',N),('american','American','CFM/4k/AAL-fuselage.png',N),('delta','Delta','CFM/4k/DAL-fuselage.png',N)]),
'b738':('737-800/Models/Liveries-800/',2048,['737_800.webp'],'Skybound',[('ryanair','Ryanair','RYR-800.png'),('klm','KLM','KLM.png'),('tui','TUI fly','TUI-800.png'),('turkish','Turkish Airlines','THY-800.png'),('transavia','Transavia','TRA-800.png'),('jet2','Jet2','Jet2.png'),('airberlin','airberlin','BER.png'),('neos','Neos','NOS.png'),('american','American','AAL.png'),('delta','Delta','DAL.png'),('united','United','UAL.png'),('alaska','Alaska Airlines','N563AS.png'),('qantas','Qantas','QFA-800.png'),('garuda','Garuda Indonesia','GIA.png'),('korean','Korean Air','KAL.png')]),
'b744':('747-400/Models/Liveries/',4096,['KLM.webp'],'KLM',[('ba','British Airways','BAW.png'),('lh','Lufthansa','DLH.png'),('af','Air France','AFR.png'),('virgin','Virgin Atlantic','VIR.png'),('singapore','Singapore Airlines','SIA.png'),('qantas','Qantas','QFA.png'),('united','United','UAL.png'),('cathay','Cathay Pacific','CPA.png'),('jal','Japan Airlines','JAL.png'),('korean','Korean Air','KAL.png'),('airindia','Air India','AIC.png'),('elal','El Al','ELY.png'),('delta','Delta','DAL.png')]),
'b788':('787-8/Models/Liveries/',2048,['BOE.webp'],'Boeing',[('american','American','AAL.png'),('delta','Delta','DAL-Livery.png'),('latam','LATAM','LATAM-Livery.png'),('star','Star Alliance','AIC-SA.png'),('continental','Continental','COA-Livery.png'),('gol','GOL','GOL.png'),('blue787','Boeing blue tail','BOE2.png')]),
'b772':('777/Models/Liveries-200/',2048,['paint1.webp'],'British Airways',[('klm','KLM','KLM.png'),('af','Air France','AFR.png'),('singapore','Singapore Airlines','SIA.png'),('emirates','Emirates','UAE.png'),('qatar','Qatar Airways','QTR.png'),('austrian','Austrian','AUA.png'),('alitalia','Alitalia','AZA.png'),('american','American','AAL.png'),('delta','Delta','DAL.png'),('united','United','UAL.png'),('ana','ANA','ANA.png'),('jal','Japan Airlines','JAL.png'),('thai','Thai','THA.png'),('boeing','Boeing','BOE.png')]),
'a388':('A380-omega/Models/Liveries/',2048,['F_WWDD.webp'],'Airbus',[('emirates','Emirates','A6-EDA.png'),('wildlife','Emirates wildlife','A6-EEI.png'),('lh','Lufthansa','D-AIMB.png'),('af','Air France','F-HPJC.png'),('ba','British Airways','G-XLEA.png'),('qantas','Qantas','VH-OQB.png'),('singapore','Singapore Airlines','9V-5KA.png'),('etihad','Etihad','ETD.png'),('malaysia','Malaysia Airlines','9M-MNA.png'),('chinasouthern','China Southern','airchina.png')]),
'conc':('Concorde/Models/Liveries/',1024,['concorde.webp'],'British Airways',[('af','Air France','AF.png'),('landor','British Airways 1984','BAL.png'),('panam','Pan Am','PA.png'),('singapore','Singapore Airlines','SIA.png'),('lh','Lufthansa','LH.png'),('jal','Japan Airlines','JAL.png'),('boac','BOAC','BOAC.png'),('twa','TWA','TWA.png'),('qantas','Qantas','QN.png'),('braniff','Braniff','BI.png'),('american','American','AA.png')]),
'b190':('b1900d/Models/Liveries/',2048,['ANZ.webp'],'Air New Zealand',[('dhl','DHL','DHK.png'),('usair','US Airways','AWE.png'),('binter','Binter','IBB.png'),('continental','Continental','N47542.png'),('labrador','Air Labrador','LAL.png'),('swissaf','Swiss Air Force','T-729.png'),('un','United Nations','ZS-OOW.png'),('redcross','Red Cross','ICRC.png')]),
'dhc6':('dhc6/Models/Liveries/',2048,['paint2_R.webp'],'Blue stripes',[('maldivian','Trans Maldivian','TMW-R.png'),('iceland','Air Iceland','FXI-R.png'),('wideroe','Widerøe','WIF-R.png'),('loganair','Loganair','LOG-R.png'),('winair','Winair','WIA-R.png'),('kenn','Kenn Borek Air','KBA-R.png'),('coast','Canadian Coast Guard','C-FCSU-R.png'),('redcross','Red Cross','HB-LRR-R.png')]),
'pc12':('PC-12/Models/Liveries/',2048,['texture.webp'],'White',[('rfds','Flying Doctors','2048x2048/rfds.png'),('lions','Lions Air','1024x1024/Lions-Air.png'),('orange','Orange','1024x1024/orange.png'),('p1','Design 1','2048x2048/civil1.png'),('p2','Design 2','2048x2048/civil2.png'),('p3','Design 3','2048x2048/civil3.png'),('p4','Design 4','2048x2048/civil4.png'),('p5','Design 5','2048x2048/civil5.png'),('p6','Design 6','2048x2048/civil6.png')]),
'cub':('J3Cub/Models/Liveries/',2048,['texture.webp'],'Yellow',[('red','Red','red-texture.png'),('blue','Blue','blue-texture.png'),('cream','Cream','cream-texture.png')]),
}
def white(im): # clear parts of a livery become white paint
    if im.mode in('RGBA','LA','P'):
        im=im.convert('RGBA'); b=Image.new('RGBA',im.size,(255,255,255,255)); b.alpha_composite(im); im=b
    return im.convert('RGB')
J={}
for k,(d,mx,tex,base,li) in L.items():
    o=A+k+'/liv/'; os.makedirs(o,exist_ok=True); J[k]=dict(tex=tex,list=[['',base]]); done={}
    for q in li:
        f=[]
        for i,p in enumerate(q[2:]):
            n=done.get(p)
            if not n:
                n=q[0]+('' if not i else '_eng' if p!=N else ''); n='engine_white' if p==N else n
                im=white(Image.open(D+d+p)); s=mx/max(im.size); im=im if s>=1 else im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS); im.save(o+n+'.webp',quality=84,method=5); done[p]=n
            f.append(n)
        J[k]['list'].append([q[0],q[1],*f])
    print(k,len(li)+1,sum(os.path.getsize(o+x) for x in os.listdir(o))//1024,'KB',flush=True)
open('/home/user/skybound/js/aircraft/liveries.js','w').write('// Paint of the player\'s aircraft, written by tools/build_liveries.py: list = [key, name, picture files that replace `tex`]; the first is the paint of the model itself.\nexport const LIVERIES = '+json.dumps(J,ensure_ascii=False).replace('"list": [[','list: [[').replace('"tex":','tex:')+';\nexport const livery = (id, k) => LIVERIES[id] && LIVERIES[id].list.find(l => l[0] === (k || \'\'));\n')
