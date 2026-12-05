"""WSL: python3 scripts/t3489/run.py. One isolated control invocation, no shim changes."""
from pathlib import Path
import os,json,hashlib,shutil,subprocess,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3489';SD=O/'sdmc';REF=R/'out/t3484/reference'
O.mkdir(parents=True,exist_ok=True)
assert not (O/'started.json').exists(),'One-shot already started; inspect preserved results'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(root):return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
def write(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
before=manifest(REF);originals={str(p.relative_to(R)):sha(p) for p in [R/'out/t3484/control/qemu.log',R/'out/t3484/restoration.json',R/'out/t3482/libhos_cpu.so']}
assert not SD.exists();shutil.copytree(REF,SD)
checks=[]
for rel in ['me1','me1/t8-cache']:
 p=SD/rel;existed=p.exists();p.mkdir(parents=True,exist_ok=True);assert p.is_dir() and os.access(p,os.R_OK|os.W_OK|os.X_OK)
 probe=p/'.t3489-write-probe';probe.write_bytes(b'host preparation probe');assert probe.read_bytes()==b'host preparation probe';probe.rename(p/'.t3489-write-probe-verified')
 checks.append(dict(path=rel,existed=existed,mode=oct(p.stat().st_mode),read_write_search=True))
write('preparation.json',dict(reference_before=before,checks=checks,originals=originals,restoration='Originals never mutated; only new out/t3489/sdmc is used. Probe files retained for evidence.'))
r=json.loads((R/'out/t3484/control/result.json').read_text());cmd=r['command'][:];idx=cmd.index('--sdmc');cmd[idx+1]=str(SD)
lib=R/'out/t3484/common/libhos_cpu.so';assert sha(lib)=='39dd0edc94ce8eb5669b840b1d2b1583a82824cc3b25d0cbd3497f7797233299'
assert sha(Path(cmd[-1]))==r['nro_sha256'];assert 'HOS_BANK_MEMORY_SIZE=0x140000000' in cmd
write('started.json',dict(command=cmd,nro_sha256=r['nro_sha256'],library_sha256=sha(lib),time=time.time()))
t=time.monotonic();maps={}
with (O/'qemu.log').open('wb') as log:
 p=subprocess.Popen(cmd,cwd=O,stdout=log,stderr=subprocess.STDOUT)
 while p.poll() is None:
  if not maps:
   for proc in Path('/proc').iterdir():
    if not proc.name.isdigit():continue
    try:
     command=(proc/'cmdline').read_bytes()
     if b'qemu-aarch64-static' not in command or str(SD).encode() not in command:continue
     lines=[x for x in (proc/'maps').read_text().splitlines() if str(lib) in x]
     if lines:maps=dict(pid=proc.name,maps=lines,library_sha256=sha(lib))
    except (OSError,ValueError):pass
  time.sleep(1)
 rc=p.returncode
log=(O/'qemu.log').read_text(errors='replace');fail=[x for x in log.splitlines() if any(k in x for k in ['filesystem error','T8B_ERROR','LIFT_VC_INIT_FAILED','BOOT','Vulkan','vulkan','unimplemented'])]
assert manifest(REF)==before
assert all(sha(R/k)==v for k,v in originals.items())
write('result.json',dict(rc=rc,elapsed_s=time.monotonic()-t,external_timeout=rc in [124,137],functional_pass=False,graphics_pass=False,cache_error_seen='cannot create directories: I/O error [sdmc:/me1/t8-cache]' in log,observations=fail[-50:],library_mapping=maps,log_sha256=sha(O/'qemu.log'),sd_after=manifest(SD),originals_unchanged=True,reference_unchanged=True))
print('FINISHED',rc,'cache_error', 'cannot create directories: I/O error [sdmc:/me1/t8-cache]' in log,'library_observed',bool(maps),flush=True)
