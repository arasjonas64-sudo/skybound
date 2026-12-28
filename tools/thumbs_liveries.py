"""card pictures of the airlines from test/liveries.js. usage: python3 -I thumbs_liveries.py DIR"""
import glob,sys,os
from PIL import Image,ImageStat
n=0
for f in sorted(glob.glob(sys.argv[1]+'/*.jpg')):
    im=Image.open(f); m=ImageStat.Stat(im.crop((500,450,950,530))).mean
    if m[2]>m[0]*1.6: print('ground looks blue:',f)
    im.resize((480,270),Image.LANCZOS).save('/home/user/skybound/assets/thumbs/'+os.path.basename(f)[:-4]+'.webp',quality=82,method=6); n+=1
print(n)
