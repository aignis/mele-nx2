from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[3];O=R/'out/t1205/utility';m=json.loads((O/'build.json').read_text());c=m['commands'][-1][:]
c[c.index('-o')+1]=str(O/'lift-corrected');c=[('-Wl,-Map='+str(O/'corrected.map')) if x.startswith('-Wl,-Map=') else x for x in c]
for i,x in enumerate(c):
 if x.startswith('/home/icasula/e1-t1205-profiler/out/t1205/objects/'):
  c[i]=str(O/'corrected'/Path(x).name);assert Path(c[i]).exists()
with (O/'corrected-link.log').open('w') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
m['variants']['corrected']=dict(binary=str(O/'lift-corrected'),sha256=hashlib.sha256((O/'lift-corrected').read_bytes()).hexdigest());m['corrected_link']=c;(O/'build.json').write_text(json.dumps(m,indent=2));print('CORRECTED LINK PASS',flush=True)
