from pathlib import Path
import collections,json
p=Path(__file__).resolve().parents[2];b=p/'bank/t450';r={}
for v in ['combined','pure']:
 for sex in ['female','male']:
  d=b/('final-'+v+'-'+sex);raw=(d/'present-0.rgba').read_bytes();pre=(d/'before-draw35-stencil.bin').read_bytes()
  checks=[]
  for i in range(8):
   for suffix in ['depth','rt0','rt1','rt2','stencil']:
    fn='draw-%04d-%s.bin'%(i,suffix);ref=p/'bank/t435'/sex/fn
    if (d/fn).exists() and ref.exists():checks.append({'file':fn,'same':(d/fn).read_bytes()==ref.read_bytes()})
  p2=(d/'present-2.rgba').read_bytes()
  entry={'stencil_before_draw35':dict(collections.Counter(pre)),'rgb_zero':sum(raw[i:i+3]==bytes(3) for i in range(0,len(raw),4)),'rgb_mean':sum(sum(raw[i:i+3]) for i in range(0,len(raw),4))/(1920*1080*3),'present1_equals_present0':(d/'present-1.rgba').read_bytes()==raw,'present2_rgb64':all(p2[i:i+3]==bytes([64])*3 for i in range(0,len(p2),4)),'draw0_7':checks}
  assert len(pre)==1920*1080 and not any(pre)
  assert entry['present1_equals_present0'] and entry['present2_rgb64']
  assert len(checks)==16 and all(c['same'] for c in checks)
  r[v+'-'+sex]=entry
print(json.dumps(r,indent=2))
