from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,'/home/icasula/e3-t76-photo-20261125/deps/usr/lib/python3/dist-packages')
from PIL import Image,ImageChops,ImageStat
bank=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True);png=bank/'png';png.mkdir(exist_ok=True);rows=[]
for frame in [2,3,4]:
 a=Image.open(bank/str(frame-1)/'present-0.png').convert('RGB');b=Image.frombytes('RGBA',(2880,1620),(bank/f'rad-frame{frame}.bgra').read_bytes(),'raw','BGRA').convert('RGB');b.save(png/f'rad-frame{frame}-native.png');b=b.resize((1920,1080),Image.Resampling.BILINEAR)
 a.save(png/f'control-frame{frame}.png');b.save(png/f'rad-frame{frame}.png');panel=Image.new('RGB',(3840,1080));panel.paste(a,(0,0));panel.paste(b,(1920,0));panel.save(png/f'compare-frame{frame}.png')
 mae=ImageStat.Stat(ImageChops.difference(a,b)).mean;green=sum(g>=100 and r<20 and bb<20 for r,g,bb in a.getdata());rows.append(dict(Bink_frame=frame,RGB_MAE=sum(mae)/3,green_pixels=green,full_control_png=str(png/f'control-frame{frame}.png'),full_RAD_png=str(png/f'rad-frame{frame}.png'),pair_png=str(png/f'compare-frame{frame}.png')))
Image.open(bank/'1686/present-0.png').save(png/'menu1686.png')
(out/'visual.json').write_text(json.dumps(dict(frames=rows,comparison='Unmodified restored baseline, not a candidate correction. Captures002/003 replay separately; no stateful consecutive-GPU validation is claimed.'),indent=2)+'\n');print(rows)
