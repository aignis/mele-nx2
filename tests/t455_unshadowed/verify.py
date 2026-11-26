from pathlib import Path
import json
p=Path(__file__).resolve().parents[2];b=p/'bank/t455';r={}
for sex in ['male','female']:
 d=b/sex;raw=(d/'unshadowed-gpu-proof.bin').read_bytes();assert raw==bytes([255])*8294400
 assert len(raw)==1920*1080*4 and all(x==255 for x in raw)
 p0=(d/'present-0.rgba').read_bytes();p2=(d/'present-2.rgba').read_bytes()
 checks={f.name:f.read_bytes()==(p/'bank/t453'/sex/f.name).read_bytes() for i in range(8) for f in d.glob(f'draw-{i:04d}-*.bin') if ('-depth' in f.name or '-rt' in f.name) and (p/'bank/t453'/sex/f.name).exists()}
 r[sex]={'white_gpu_bytes':len(raw),'present1_equals_present0':p0==(d/'present-1.rgba').read_bytes(),'present2_rgb64':all(p2[i:i+3]==b'@@@' for i in range(0,len(p2),4)),'initial_readbacks':checks,'clear_log':[s for s in (d/'run.log').read_text(errors='replace').splitlines() if 'T455_UNSHADOW' in s]}
 assert all(checks.values()) and len(checks)==8 and r[sex]['present1_equals_present0'] and r[sex]['present2_rgb64']
print(json.dumps(r,indent=2))
