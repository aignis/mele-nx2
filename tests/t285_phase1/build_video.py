#!/usr/bin/env python3
import concurrent.futures, hashlib, json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'out/t285'; OBJ=OUT/'objects';OBJ.mkdir(exist_ok=True)
include_digest=hashlib.sha256(b''.join(p.read_bytes() for p in sorted((OUT/'overlay').rglob('*.h')) if p.is_file())).digest()
flags=json.loads((OUT/'flags.json').read_text()); sources=json.loads((OUT/'sources.json').read_text())
def build(source):
 p=Path(source); name=hashlib.sha256(source.encode()).hexdigest()[:12]+'-'+p.name
 obj=OBJ/(name+'.o');log=OBJ/(name+'.log');stamp=OBJ/(name+'.sha')
 digest=hashlib.sha256(p.read_bytes()+json.dumps(flags).encode()+include_digest).hexdigest()
 if obj.exists() and stamp.exists() and stamp.read_text()==digest:return {'source':source,'object':str(obj),'rc':0,'cached':True}
 if p.suffix=='.c':
  cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(OUT/'sysroot'),'-std=c11','-O2','-ffunction-sections','-fdata-sections','-Dlift_session_build=t590_diag_build','-Dlift_session_run=t590_diag_run','-I'+str(OUT/'overlay'),'-MD','-c',source,'-o',str(obj)]
 else:cmd=['/usr/bin/clang++-19',*flags,'-c',source,'-o',str(obj)]
 with log.open('w') as stream:r=subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT)
 if r.returncode==0:stamp.write_text(digest)
 return {'source':source,'object':str(obj),'command':cmd,'rc':r.returncode,'log':str(log)}
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 pending={};queue=iter(sources)
 def submit():
  source=next(queue,None)
  if source is not None:pending[pool.submit(build,source)]=source
 for _ in range(3):submit()
 failed=False
 while pending:
  done,_=concurrent.futures.wait(pending,return_when=concurrent.futures.FIRST_COMPLETED)
  for future in done:
   pending.pop(future);r=future.result();results.append(r)
   print(Path(r['source']).name,r['rc'],flush=True)
   (OUT/'compile-results.json').write_text(json.dumps(results,indent=2))
   if r['rc']!=0:failed=True
  if failed:
   for future in pending:future.cancel()
   break
  for _ in done:submit()
(OUT/'video-source-manifest.json').write_text(json.dumps(dict(flags=flags,include_sha256=include_digest.hex(),sources=[dict(path=x,sha256=hashlib.sha256(Path(x).read_bytes()).hexdigest()) for x in sources]),indent=2))
print('FAILED',sum(r['rc']!=0 for r in results),flush=True)

if any(r['rc']!=0 for r in results):raise SystemExit(1)
