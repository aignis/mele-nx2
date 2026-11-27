from pathlib import Path
import os, subprocess, json, re, hashlib
bank=Path('/home/icasula/e1-t427-pc-bank/t469'); cap=Path('/home/icasula/e3-t284-bank/capture/jobdump')
results={}
for name in ['regressions','replay']:
 d=bank/(name+'-run');d.mkdir(exist_ok=True);(d/'data').mkdir(exist_ok=True)
 env=dict(os.environ,XDG_DATA_HOME=str(d/'data'),VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json');env.pop('T413_REPLAY_DRAIN',None)
 args=[str(bank/name)]
 if name=='replay':
  for i,target in [(5724,'0x55c20000'),(5725,'0x56420000'),(5726,'0x55c20000')]:args += [str(cap/('flip_%d.me1cap'%i)),target]
 with (d/'run.log').open('w') as log:
  r=subprocess.run(['xvfb-run','-a','-s','-screen 0 1920x1080x24']+args,cwd=d,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
 text=(d/'run.log').read_text();assert r.returncode==0,text[-2000:]
 if name=='regressions':assert 'ALL_DIRTY_SCANNER_REGRESSIONS_PASS' in text
 else:
  metrics=re.search(r'T469 gpu_ns=(\d+) gpu_ts_submits=(\d+)',text);assert metrics,text[-1000:]
  bits=re.search(r'T469 timestamps valid_bits=(\d+)',text);assert bits
  assert int(bits[1])==0 or (int(metrics[1])>0 and int(metrics[2])>0)
 results[name]={'rc':r.returncode,'timestamps':re.findall(r'T469[^\n]+',text),'hashes':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in d.glob('present-*.rgba')}}
 print(name,results[name],flush=True)
 (bank/'results.json').write_text(json.dumps(results,indent=2))
