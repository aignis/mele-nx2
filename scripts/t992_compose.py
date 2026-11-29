"""Compose the HASH_FULL coherence pair from exact physical 83."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess
R=Path(__file__).resolve().parents[1];O=R/'out/t992';B=Path('/home/icasula/e2-t965-nro83')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def run(cmd,log,cwd=R,env=None):
 with (O/log).open('w') as f:subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
 assert shutil.disk_usage('/mnt/c').free>20_000_000_000
 O.mkdir(parents=True,exist_ok=True)
 dp=Path('/home/icasula/e1-t992-import-rescan/out/t992/delivery.json');d=json.loads(dp.read_text())
 assert d['commit'].startswith('8aa2a208');assert d['variant_delta']==['src__video_core__buffer_cache__buffer_cache.cpp.o']
 a=d['variants']['control-full']['members'];b=d['variants']['probe-full']['members']
 assert a.keys()==b.keys();assert [n for n in a if a[n]!=b[n]]==d['variant_delta']
 for n in ['lift-gen','pd3-gen','codex-imports']:
  p=R/'out'/n
  if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
 prior=json.loads((B/'out/t965/link-command.json').read_text());env=os.environ.copy();env.update(prior['env'])
 before=json.loads((B/'out/t965/after-objects.json').read_text());assert len(before)==61
 result=dict(task='T992',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),base83='d8d0201a',input_delivery_sha256=sha(dp),variant_delta=d['variant_delta'],unit_tests=json.loads((dp.parent/'verification.json').read_text()),variants={},FTP=False,physical_validation=False,limitations='Finish changes timing and waits GPU work but never stops guest writers; excludes full GPU-owned pages including edge pages and GPU images. No DeviceLost or correctness conclusion for excluded ranges.')
 for variant,name in [('control-full','85-coherence-control-full-ME1'),('probe-full','86-coherence-probe-full-ME1')]:
  v=d['variants'][variant];lib=Path(v['library']);assert sha(lib)==v['sha256'];assert v['hash_mode']=='HASH_FULL'
  build=R/'runtime/switch'/('build-'+name);build.mkdir(exist_ok=True)
  for p in (B/'runtime/switch/build-83-import-progress-audio-ME1').iterdir():
   if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(p,build/p.name)
  assert {p.name:sha(p) for p in build.glob('*.o')}==before
  cmd=[x.replace('83-import-progress-audio-ME1',name) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(lib)) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
  save(O/(variant+'-link-command.json'),dict(command=cmd,env=prior['env']))
  run(cmd,variant+'-run-link.log',R/'runtime/switch',env)
  assert {p.name:sha(p) for p in build.glob('*.o')}==before;assert sha(lib)==v['sha256']
  nro=R/'dist'/(name+'.nro');elf=build/(name+'-nx2.elf')
  run(['python3','scripts/check_nro.py',str(nro),str(elf)],variant+'-check-nro.log')
  print(variant,'LINK CHECK PASS',sha(nro),nro.stat().st_size,flush=True)
  run(['python3','scripts/e2_audit_09_isa.py',str(elf),str(O/(variant+'-isa.json'))],variant+'-isa.log')
  result['variants'][variant]=dict(nro=str(nro),bytes=nro.stat().st_size,sha256=sha(nro),elf=str(elf),library=str(lib),library_sha256=sha(lib),unchanged_runtime_objects=61,check_nro='PASS',isa='PASS',hash_mode='HASH_FULL',probe_enabled=v['probe_enabled'])
  save(O/'delivery.json',result)
 save(O/'objects.json',before)
 q=json.loads(Path('/home/icasula/e2-t1008-nro84/out/t1008/qemu-command.json').read_text());q['command']=[x.replace('/home/icasula/e2-t1008-nro84/out/t1008','/home/icasula/e2-t992-nro-pair/out/t992').replace('E2 T1008 NRO84 inherited CPU-HLE control','E2 T992 pair inherited CPU-HLE control') for x in q['command']]
 save(O/'qemu-command.json',q);run(q['command'],'qemu-run.log')
 result['qemu']=dict(status='PASS',scope=q['scope']);result['c_free_after']=shutil.disk_usage('/mnt/c').free;save(O/'delivery.json',result)
 print('PAIR COMPLETE',flush=True)
if __name__=='__main__':main()
