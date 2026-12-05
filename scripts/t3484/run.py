"""One serial execution per exact NRO; archive mutable SD then restore hash reference."""
import os,json,hashlib,shutil,subprocess,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3484';SD=R/'out/t3471/sdmc';REF=O/'reference';COMMON=O/'common';COMMON.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,d):Path(p).write_text(json.dumps(d,indent=2))
def roots():return list(p for p in SD.iterdir()if p.name!='me1')+list(p for p in (SD/'me1').iterdir()if p.name not in ['ME1','guest_image.bin'])
def inventory(root):return {str(p.relative_to(root)):sha(p)for p in root.rglob('*')if p.is_file()}
def idle():
 users=[]
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit()or int(proc.name)==os.getpid():continue
  try:
   cmd=(proc/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace')
   if str(SD)in cmd:users.append((proc.name,'cmdline'))
   for fd in [proc/'cwd',*list((proc/'fd').iterdir())]:
    try:
     path=os.readlink(fd)
     if path==str(SD)or path.startswith(str(SD)+'/'):users.append((proc.name,str(fd)))
    except OSError:pass
  except (OSError,PermissionError):continue
 assert not users,users
 return True
def archive(dest):
 idle();dest.mkdir(parents=True,exist_ok=False)
 for p in roots():
  q=dest/p.relative_to(SD);q.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(p),str(q))
def restore():
 assert not roots()
 for p in REF.iterdir():
  if p.name=='manifest.json':continue
  q=SD/p.name
  if p.is_dir():shutil.copytree(p,q,dirs_exist_ok=True)
  else:shutil.copyfile(p,q)
 actual={}
 for p in roots():
  if p.is_dir():actual.update({str(q.relative_to(SD)):sha(q)for q in p.rglob('*')if q.is_file()})
  else:actual[str(p.relative_to(SD))]=sha(p)
 assert actual==load(REF/'manifest.json')['files'],'Reference file/hash/absence mismatch'
 return actual
assert not (O/'execution-started.json').exists(),'One-shot guard: execution already started; inspect preserved evidence'
idle();plan=load(O/'invocations.json');binding=load(O/'binding.json');assert binding['validated_by_e1'];e=binding['recipe'];assert sha(binding['receipt'])==binding['receipt_sha256']
for item in plan['inputs']:assert sha(item['path'])==item['sha256'],item['path']
loader=R/'out/t2130-qemu/loader/src/hosrun';lib=Path(binding['library']);assert sha(loader)==e['loader_sha256'];assert sha(lib)==e['library_sha256'];shutil.copyfile(lib,COMMON/'libhos_cpu.so');assert sha(COMMON/'libhos_cpu.so')==e['library_sha256']
# Preserve metadata and hash baseline before any NRO executes.
asset_paths=[SD/'me1/guest_image.bin',*sorted(p for p in (SD/'me1/ME1').rglob('*')if p.is_file())]
assets=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size,mtime_ns=p.stat().st_mtime_ns)for p in asset_paths];save(O/'assets.json',assets)
assert not REF.exists();REF.mkdir()
for p in roots():
 q=REF/p.relative_to(SD);q.parent.mkdir(parents=True,exist_ok=True)
 if p.is_dir():shutil.copytree(p,q)
 else:shutil.copyfile(p,q)
files=inventory(REF);assert files==load(R/'out/t3475/reference/manifest.json')['files'],'SD differs from original immutable reference';save(REF/'manifest.json',dict(files=files,absences='Every mutable file outside this exact inventory must be absent at each start',scope='All SD entries except shared ME1 asset tree and guest_image'))
ref_digest=sha(REF/'manifest.json');archive(O/'preexisting');save(O/'execution-started.json',dict(time=time.time(),recipe=e,reference_sha256=ref_digest,common_shim_sha256=sha(COMMON/'libhos_cpu.so'),assets_manifest_sha256=sha(O/'assets.json')))
results=[]
try:
 for row in plan['runs']:
  idle();baseline=restore();assert sha(REF/'manifest.json')==ref_digest
  assert sha(row['nro'])==row['nro_sha256'];assert sha(loader)==e['loader_sha256'];assert sha(COMMON/'libhos_cpu.so')==e['library_sha256']
  cmd=row['command'];cmd=[('LD_LIBRARY_PATH='+str(COMMON)if x.startswith('LD_LIBRARY_PATH=')else x)for x in cmd]
  d=Path(row['cwd']);save(d/'start.json',dict(command=cmd,nro_sha256=row['nro_sha256'],mutable_files=baseline,reference_sha256=ref_digest,assets_manifest_sha256=sha(O/'assets.json')))
  start=time.time()
  assert 'HOS_BANK_MEMORY_SIZE=0x140000000' in cmd and 'HOS_CPU_CORES=6' in cmd
  mapped={}
  with (d/'qemu.log').open('wb')as log:
   p=subprocess.Popen(cmd,cwd=d,stdout=log,stderr=subprocess.STDOUT)
   while p.poll() is None:
    for proc in Path('/proc').iterdir():
     if not proc.name.isdigit():continue
     try:
      c=(proc/'cmdline').read_bytes()
      if b'qemu-aarch64-static' not in c or row['nro'].encode() not in c:continue
      matches=[l for l in (proc/'maps').read_text().splitlines()if str(COMMON/'libhos_cpu.so') in l]
      if matches:mapped[proc.name]=dict(command=c.decode(errors='replace'),maps=matches,library_sha256=sha(COMMON/'libhos_cpu.so'),observed_at=time.time())
     except (OSError,ProcessLookupError):pass
    time.sleep(0.25)
  save(d/'loaded-library.json',dict(observed=bool(mapped),processes=mapped,expected_sha256=e['library_sha256']))
  idle();text=(d/'qemu.log').read_text(errors='replace');archive(d/'sd-after')
  for a in assets:
   st=Path(a['path']).stat();assert (st.st_size,st.st_mtime_ns)==(a['bytes'],a['mtime_ns']),'Shared resource changed: '+a['path']
  assert sha(row['nro'])==row['nro_sha256'];assert sha(loader)==e['loader_sha256'];assert sha(COMMON/'libhos_cpu.so')==e['library_sha256']
  lines=text.splitlines();interesting=[l for l in lines if any(k in l.lower()for k in ['fatal','error','fail','affinity','2c0','vulkan','present','exit','main thread','unknown'])]
  r=dict(label=row['label'],nro_sha256=row['nro_sha256'],command=cmd,rc=p.returncode,elapsed_s=time.time()-start,external_timeout=p.returncode in [124,137],functional_pass=False,log_sha256=sha(d/'qemu.log'),last_observed=interesting[-60:],log_tail=lines[-35:],same_reference_verified=True,prior_process_absent=True,resources_metadata_unchanged=True,outputs=str(d/'sd-after'),phase_claims='Last observed original log only; neither rc=0 nor timeout attests graphics/presentation/automatic closure')
  save(d/'result.json',r);results.append(r);save(O/'results.json',dict(task='T3484',status='OBSERVED_NOT_GLOBAL_PASS',runs=results,graphics_dependency='T3464/T3467 remains unaccredited',reference_sha256=ref_digest));print(row['label'],'rc',p.returncode,'last',interesting[-3:],flush=True)
finally:
 idle()
 if roots():archive(O/'interrupted-sd')
 restored=restore()
 save(O/'restoration.json',dict(status='PASS_REFERENCE_RESTORED_HASHES_AND_ABSENCES',mutable_files=restored,reference_manifest_sha256=ref_digest,physical_SD_touched=False))
assert sha(REF/'manifest.json')==ref_digest
print('DONE three one-shot executions; shared SD restored; originals archived')
