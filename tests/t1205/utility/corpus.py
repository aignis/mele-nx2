from pathlib import Path
import sys,json,subprocess,concurrent.futures,hashlib,shutil
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'tests/t1205'))
from transform import transform
O=R/'out/t1205/utility/corrected';O.mkdir(parents=True,exist_ok=True)
I=Path('/mnt/v/masseffect/me1-sw2/out/profiler84-inputs');m=json.loads((I/'compilation-manifest.json').read_text());prior={Path(e['name']).stem:e for e in json.loads(Path('/home/icasula/e1-t1205-profiler/out/t1205/corpus.json').read_text())['objects']}
def one(e):
 s=I/e['source']['relative_path'];raw=s.read_bytes();assert hashlib.sha256(raw).hexdigest()==e['source']['sha256'];p=O/Path(e['name']).with_suffix('.s');out=p.with_suffix('.o')
 original=Path('/home/icasula/e1-t1205-profiler/out/t1205/corpus')/p.name
 previous=p.read_bytes() if p.exists() else b''
 lines=original.read_text().splitlines(keepends=True);counts={k:prior[p.stem][k] for k in ['entries','returns','unknown','tails']};changed=0
 for i,line in enumerate(lines):
  if line.strip()=='bl lift_fixed720_stub':
   assert lines[i-1].strip()=='// PF END' and lines[i-4].strip()=='.word 3, 0'
   for j in range(i-7,i):lines[j]=''
   counts['unknown']-=1;changed+=1
  if line.strip() in ['b _recomp_indirect_jump','b    _recomp_call_shim']:
   assert lines[i-1].strip()=='// PF END' and lines[i-4].strip()=='.word 3, 0'
   kind=9 if line.strip()=='b _recomp_indirect_jump' else 2
   lines[i-4]=lines[i-4].replace('.word 3, 0','.word '+str(kind)+', 0');counts['unknown']-=1;counts['tails' if kind==9 else 'returns']+=1;changed+=1
 text=''.join(lines)
 # Removing every inserted hook must recover the original effective source exactly.
 import re
 assert re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',text,flags=re.S).encode()==raw
 p.write_text(text)
 c=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-c',str(p),'-o',str(out)]
 original=Path('/home/icasula/e1-t1205-profiler/out/t1205/corpus')/p.name
 if p.read_bytes()==original.read_bytes():shutil.copyfile(Path('/home/icasula/e1-t1205-profiler/out/t1205/objects')/out.name,out)
 elif previous!=p.read_bytes() or not out.exists():
  v=subprocess.run(c,capture_output=True,text=True);assert not v.returncode,v.stderr
 return dict(name=e['name'],source_sha256=hashlib.sha256(raw).hexdigest(),sha256=hashlib.sha256(out.read_bytes()).hexdigest(),counts=counts)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(one,m['objects']))
(O/'manifest.json').write_text(json.dumps(results,indent=2));print('CORRECTED CORPUS PASS',len(results),flush=True)
