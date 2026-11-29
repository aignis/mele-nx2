"""Link diagnostic 84 from sealed physical 83 and the single T1008 object."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess
R=Path(__file__).resolve().parents[1]; O=R/'out/t1008'; B=Path('/home/icasula/e2-t965-nro83'); NAME='84-object-wakes-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''): h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def run(cmd,log,cwd=R,env=None):
 with (O/log).open('w') as f:subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
 assert shutil.disk_usage('/mnt/c').free>20_000_000_000
 O.mkdir(parents=True,exist_ok=True)
 control=B/'dist/83-import-progress-audio-ME1.nro'
 assert sha(control)=='f5f3d945984b90492607f3429e7ba534bfb36e5d1ef6e75c807c9f3e5a215050'
 dp=Path('/home/icasula/e1-t1008-object-wakes83/out/t1008/delivery.json');d=json.loads(dp.read_text());obj=Path(d['object']['path']);lib=Path(d['graphics_library']['path'])
 assert sha(obj)==d['object']['sha256'];assert sha(lib)==d['graphics_library']['sha256']
 src=B/'runtime/switch/build-83-import-progress-audio-ME1';build=R/'runtime/switch'/('build-'+NAME);build.mkdir(exist_ok=True)
 for p in src.iterdir():
  if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(p,build/p.name)
 before={p.name:sha(p) for p in build.glob('*.o')};assert before==json.loads((B/'out/t965/after-objects.json').read_text());assert len(before)==61;assert before['sw_libc_shims.o']==d['object']['control_sha256']
 shutil.copy2(obj,build/'sw_libc_shims.o')
 after={p.name:sha(p) for p in build.glob('*.o')};assert [n for n in before if before[n]!=after[n]]==['sw_libc_shims.o']
 for n in ['lift-gen','pd3-gen','codex-imports']:(R/'out'/n).symlink_to(B/'out'/n,target_is_directory=True)
 prior=json.loads((B/'out/t965/link-command.json').read_text());cmd=[x.replace('83-import-progress-audio-ME1',NAME) for x in prior['command']]
 env=os.environ.copy();env.update(prior['env'])
 save(O/'link-command.json',dict(command=cmd,env=prior['env']))
 run(cmd,'run-link.log',R/'runtime/switch',env)
 assert after=={p.name:sha(p) for p in build.glob('*.o')};assert sha(lib)==d['graphics_library']['sha256']
 nro=R/'dist'/(NAME+'.nro');elf=build/(NAME+'-nx2.elf')
 run(['python3','scripts/check_nro.py',str(nro),str(elf)],'check-nro.log')
 run(['python3','scripts/e2_audit_09_isa.py',str(elf),str(O/'isa.json')],'isa.log')
 save(O/'objects.json',dict(control=before,candidate=after))
 save(O/'delivery.json',dict(task='T1008',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),base83='d8d0201a',input_delivery_sha256=sha(dp),control_sha256=sha(control),nro=dict(path=str(nro),bytes=nro.stat().st_size,sha256=sha(nro)),elf=dict(path=str(elf),sha256=sha(elf)),object=d['object'],library=d['graphics_library'],unchanged_objects=60,configuration=prior['command'][6:],unit_tests='Reuse E1 T984/T981, 4e550e25, exact patch',check_nro='PASS',isa='PASS',qemu='PENDING',review='PENDING Investigador',FTP=False,physical_validation=False,c_free_after=shutil.disk_usage('/mnt/c').free))
 print('LINK CHECK_NRO ISA PASS',sha(nro),nro.stat().st_size,flush=True)
if __name__=='__main__':main()
