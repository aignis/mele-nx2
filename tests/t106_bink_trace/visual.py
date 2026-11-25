from pathlib import Path
import sys,json,hashlib
from PIL import Image,ImageChops,ImageStat
bank=Path(sys.argv[1]);png=bank/'png';png.mkdir(exist_ok=True);rows=[]
for label,path,frame in [('control',Path('/home/icasula/e3-t103-frames/png/control-frame2.png'),2),('final',bank/'1/present-0.png',2),('wave64',Path('/home/icasula/e3-t106-wave-candidate/001/present-0.png'),2),('allwg',Path('/home/icasula/e3-t106-allwg-candidate/001/present-0.png'),2),*[(f'stateful{k}',bank/f'stateful/present-{k}.png',k+2) for k in range(3)]]:
 if not path.exists():continue
 a=Image.open(path).convert('RGB');b=Image.open(f'/home/icasula/e3-t103-frames/png/rad-frame{frame}.png').convert('RGB');mae=sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3;green=sum(g>=100 and r<20 and bb<20 for r,g,bb in a.getdata());a.save(png/f'{label}-frame{frame}.png');panel=Image.new('RGB',(3840,1080));panel.paste(a,(0,0));panel.paste(b,(1920,0));panel.save(png/f'{label}-vs-rad-frame{frame}.png');rows.append(dict(label=label,frame=frame,RGB_MAE=mae,green_pixels=green,PNG=str(png/f'{label}-frame{frame}.png')))
Image.open(bank/'1686/present-0.png').save(png/'menu1686.png');(bank/'visual.json').write_text(json.dumps(rows,indent=2));print(rows)
