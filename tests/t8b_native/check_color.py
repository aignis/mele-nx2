"""Analyze only C++/libpng-generated GPU output PNGs; no image conversion or normalization."""
from pathlib import Path
from PIL import Image,ImageChops
import json,hashlib
p=Path(__file__).resolve().parents[2];out=p.parent/'e3-t8b-nodrain-color-20261123';results={}
for frame,ref in [('2268',p.parent/'e3-t5-target1-20261123/flip_2268_target_56420000_run16.png'),('1686',p.parent/'e3-t5-generic-20261123/1686/flip_1686_presented.png')]:
 d=out/frame;png=d/'present-1.png';a=Image.open(png).convert('RGB');b=Image.open(ref).convert('RGB');diff=ImageChops.difference(a,b)
 run=json.loads((d/'result.json').read_text());traces=run['traces']
 assert run['gpu_drain_count']==6
 for control in ['negative','positive']:
  end=next(i for i,l in enumerate(traces) if 'T8B_INVALIDATE '+control in l)
  start=max(i for i,l in enumerate(traces[:end]) if 'T8B_ABI present result=0' in l)
  assert not any('T8B_DRAIN' in l for l in traces[start+1:end])
 register=next(i for i,l in enumerate(traces) if 'T8B_ABI register_buffers' in l);probe=next(i for i,l in enumerate(traces) if 'PNG=submit-0.png' in l);returned=next(i for i,l in enumerate(traces) if 'T8B_ABI submit_gfx' in l);poison=next(i for i,l in enumerate(traces) if 'T8B_POISON' in l);displayed=next(i for i,l in enumerate(traces) if 'T8B_PRESENT' in l)
 assert register<probe<returned<poison<displayed and any('GPU_DEVICE_IDLE' in l for l in traces[register+1:probe])
 result=dict(gpu_idle_before_probe=True,poison_before_first_present=True,path=str(png),sha256=hashlib.sha256(png.read_bytes()).hexdigest(),reference=str(ref),reference_sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),size=a.size,nonblack_pixels=sum(v!=(0,0,0) for v in a.getdata()),different_rgb_pixels=sum(x!=y for x,y in zip(a.getdata(),b.getdata())),max_channel_delta=max(e[1] for e in diff.getextrema()),difference_bbox=diff.getbbox(),post_submit_poison_bit_exact=(d/'submit-0.rgba').read_bytes()==(d/'present-1.rgba').read_bytes(),unrelated_invalidate_bit_exact=(d/'present-1.rgba').read_bytes()==(d/'present-2.rgba').read_bytes(),target_invalidate_uniform_gray=(d/'present-3.rgba').read_bytes()==bytes([64,64,64,255])*(1920*1080))
 assert result['different_rgb_pixels']<= (164 if frame=='2268' else 21) and result['max_channel_delta']<= (10 if frame=='2268' else 1)
 assert result['post_submit_poison_bit_exact'] and result['unrelated_invalidate_bit_exact'] and result['target_invalidate_uniform_gray'];results[frame]=result
(out/'comparison.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
