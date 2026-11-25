from pathlib import Path
import sys,json,hashlib,shutil
sys.path.insert(0,'/home/icasula/e3-t76-photo-20261125/deps/usr/lib/python3/dist-packages')
from PIL import Image,ImageChops,ImageStat
bank=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True);png=bank/'png';png.mkdir(exist_ok=True)
for label,rd in [('control','run-q-10-0-0-0-0'),('finish','run-q-10-0-0-3-0')]:shutil.copy2(Path('/home/icasula/e3-t89-bank')/rd/'present-0.png',png/(label+'.png'))
b=(bank/'rad-frame2.bgra').read_bytes();assert len(b)==2880*1620*4
rad=Image.frombytes('RGBA',(2880,1620),b,'raw','BGRA').convert('RGB');rad.save(png/'rad-frame2-native.png');rad=rad.resize((1920,1080),Image.Resampling.BILINEAR);rad.save(png/'rad-frame2-1920.png')
a=Image.open(png/'control.png').convert('RGB');c=Image.open(png/'finish.png').convert('RGB');assert a.size==c.size==rad.size
regions={'full':[0,0,1920,1080],'upper_hull':[100,30,1000,450],'hull_and_masts':[600,180,1250,550],'core':[960,480,1320,940],'beam':[0,620,1920,780],'space_upper_right':[1400,0,1920,550],'space_bottom_left':[0,800,700,1080]}
r={}
for name,box in regions.items():
 aa=a.crop(box);cc=c.crop(box);rr=rad.crop(box);ma=ImageStat.Stat(ImageChops.difference(aa,rr)).mean;mc=ImageStat.Stat(ImageChops.difference(cc,rr)).mean;better=worse=equal=changed=green=green_same=green_finish=0
 for av,cv,rv in zip(aa.getdata(),cc.getdata(),rr.getdata()):
  da=sum(abs(x-y) for x,y in zip(av,rv));dc=sum(abs(x-y) for x,y in zip(cv,rv));better+=dc<da;worse+=dc>da;equal+=dc==da;changed+=av!=cv
  is_green=av[1]>=100 and av[0]<20 and av[2]<20;green+=is_green;green_same+=is_green and av==cv;green_finish+=cv[1]>=100 and cv[0]<20 and cv[2]<20
 r[name]={'box':box,'changed_pixels':changed,'mean_abs_RGB_control':ma,'mean_abs_RGB_finish':mc,'mean_abs_control':sum(ma)/3,'mean_abs_finish':sum(mc)/3,'closer_pixels':better,'farther_pixels':worse,'equal_distance_pixels':equal,'green_pixels_control':green,'unchanged_green_pixels':green_same,'green_pixels_finish':green_finish}
diff=ImageChops.difference(a,c);diff.point(lambda x:min(255,x*4)).save(png/'difference-x4.png')
# Full-size side-by-side; individual panels remain1920x1080.
contact=Image.new('RGB',(5760,1080));contact.paste(a,(0,0));contact.paste(c,(1920,0));contact.paste(rad,(3840,0));contact.save(png/'control-finish-rad.png')
result={'images':{f.name:{'path':str(f),'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'size':list(Image.open(f).size)} for f in png.glob('*.png')},'RAD_BGRA_sha256':hashlib.sha256(b).hexdigest(),'regions':r,'QEMU_runs':0}
(out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(r,indent=2))
