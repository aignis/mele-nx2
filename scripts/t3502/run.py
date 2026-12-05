"""T3496: complete isolated SD, verify every input, run exact control once."""
import os,json,hashlib,shutil,subprocess,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');SD=R/'out/t3489/sdmc';O=R/'out/t3502';O.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def save(n,d):(O/n).write_text(json.dumps(d,indent=2))
def inv(paths):return {str(p.relative_to(SD)):sha(p) for root in paths for p in ([root] if root.is_file() else root.rglob('*')) if p.is_file()}
assert not (O/'started.json').exists(),'One-shot guard'
assert str(SD/'me1/ME1') in Path('/proc/self/mountinfo').read_text(),'Shared read-only bind mount required'
assets=json.loads((R/'out/t3484/assets.json').read_text())
guest=SD/'me1/guest_image.bin'
if not guest.exists():shutil.copy2(R/'out/t3471/sdmc/me1/guest_image.bin',guest)
checks=[]
for a in assets:
 rel=Path(a['path']).relative_to(R/'out/t3471/sdmc');p=SD/rel
 assert p.stat().st_size==a['bytes'],str(p)
 digest=sha(p);assert digest==a['sha256'],str(p)
 checks.append(dict(path=str(p),resolved=str(p.resolve()),bytes=p.stat().st_size,sha256=digest,readable=os.access(p,os.R_OK)))
 assert checks[-1]['readable']
prep=json.loads((R/'out/t3489/preparation.json').read_text())
for rel,digest in prep['reference_before'].items():
 p=SD/rel;assert sha(p)==digest,rel
 checks.append(dict(path=str(p),bytes=p.stat().st_size,sha256=digest,readable=True))
started=json.loads((R/'out/t3489/started.json').read_text());cmd=[x.replace('T3264-OFF-ME1.nro','T3490-BLACKBOX-AUTO-ME1.nro').replace('/out/t3264/','/out/t3490/') for x in started['command']];started['nro_sha256']='af2f789623005a4951752c05cb66d82a583bc5f001ee8337f4413cff2e65caee'
inputs=[R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro',R/'out/t3484/common/libhos_cpu.so',R/'out/t3482/libhos_cpu.so',R/'out/t2130-qemu/loader/src/hosrun',R/'out/t3471/input.txt']
for p in inputs:checks.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p),readable=os.access(p,os.R_OK)))
assert sha(inputs[0])==started['nro_sha256'];assert sha(inputs[1])==sha(inputs[2])==started['library_sha256']
assert all(c['readable'] for c in checks)
mutable=[SD/'switch',SD/'manifest.json',SD/'me1/overlay.cfg',SD/'me1/savedata']
baseline=inv(mutable);ref=O/'reference';assert not ref.exists();ref.mkdir()
for p in mutable:
 q=ref/p.relative_to(SD);q.parent.mkdir(parents=True,exist_ok=True)
 if p.is_dir():shutil.copytree(p,q)
 else:shutil.copy2(p,q)
cache_before=inv([SD/'me1/t8-cache']);runs_before=inv([SD/'me1/runs']);save('runs-before.json',runs_before)
save('preflight.json',dict(status='PASS_INPUTS',checks=checks,mutable=baseline,cache=cache_before,shared_assets_readonly=True,guest_copy_sha256=sha(guest),command=cmd))
print('PREFLIGHT PASS',len(checks),'inputs',flush=True)
save('started.json',dict(command=cmd,time=time.time()))
t=time.time();samples=[]
try:
 with (O/'qemu.log').open('wb') as log:
  p=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=O)
  while p.poll() is None:
   for proc in Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
     c=(proc/'cmdline').read_bytes()
     if b'qemu-aarch64-static' in c and b'/hosrun' in c:
      maps=(proc/'maps').read_text();status=(proc/'status').read_text()
      if 'libhos_cpu.so' in maps and len(samples)<3:samples.append(dict(pid=proc.name,maps=maps,status=status))
    except (OSError,PermissionError):pass
   time.sleep(2)
 rc=p.returncode
finally:
 changed=inv(mutable)
 for rel,h in runs_before.items():assert sha(SD/rel)==h,('prior run changed',rel)
 newruns={rel:h for rel,h in inv([SD/'me1/runs']).items() if rel not in runs_before}
 for rel,h in newruns.items():
  dst=O/'sd-after'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(SD/rel,dst)
 save('new-run-files.json',newruns)
 for rel,digest in baseline.items():
  q=SD/rel
  if not q.exists() or sha(q)!=digest:shutil.copy2(ref/rel,q)
 restored=inv(mutable);assert restored==baseline
 save('restoration.json',dict(status='PASS_HASHES_AND_ABSENCES',files=restored,cache_before=cache_before,cache_after=inv([SD/'me1/t8-cache']),cache_preserved=True))
text=(O/'qemu.log').read_text(errors='replace');lines=text.splitlines()
keys=['LIFT_IMAGE','LIFT_ARENA','HID','RUN_END','RV_FRAME','vk_instance','Assertion','abort','TELEMETRY_ERROR']
observed={k:[l for l in lines if k in l][-15:] for k in keys}
save('process-samples.json',samples)
save('result.json',dict(rc=rc,elapsed_s=time.time()-t,functional_pass=False,graphics_pass=False,observed=observed,telemetry_separate=observed['TELEMETRY_ERROR'],log_sha256=sha(O/'qemu.log'),note='Only explicit observed milestones; missing error does not imply PASS'))
print(json.dumps(dict(rc=rc,observed=observed)),flush=True)
