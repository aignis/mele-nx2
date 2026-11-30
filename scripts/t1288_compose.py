from pathlib import Path
import json,subprocess,hashlib,shutil,os,re,concurrent.futures
R=Path(__file__).resolve().parents[1];O=R/'out/t1288';B=Path('/home/icasula/e2-t1274-compose108');BO=B/'out/t1274-compose108';N='112-overlay-visible-ME1';OLD='108-cpu-metrics-ME1';D=R/'runtime/switch'/('build-'+N);BD=B/'runtime/switch'/('build-'+OLD)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(list(map(str,c)),cwd=cwd,env=env,stdout=f,stderr=f,check=True)
def main():
 O.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True)
 assert sha(B/'dist'/(OLD+'.nro'))=='818fa6bb8e3093429d36fbceacb61f0b46244bc121d4701352221ec95c009886'
 ref=json.loads((BO/'validation.json').read_text());expected={p.name:sha(p) for p in BD.glob('*.o')};rr=json.loads((BO/'e1-inputs/e2-recipe.json').read_text());assert expected==rr['all_original_objects']|rr['replace']
 assert not (D/(N+'-nx2.elf')).exists()
 for p in BD.iterdir():
  if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(p,D/p.name)
 cmd=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1268/command.json').read_text());i=cmd.index('-c');cmd=cmd[:i]+['-c',str(R/'runtime/switch/source/lift_overlay.c'),'-o',str(D/'lift_overlay.o')];cmd.insert(1,'-I'+str(R/'runtime/switch/source'));run(cmd,'compile-overlay.log');write(O/'compile-command.json',cmd)
 for n in ['lift-gen','pd3-gen','codex-imports']:
  p=R/'out'/n
  if not p.exists():p.symlink_to(Path('/home/icasula/e2-t1214-profiler/out')/n,target_is_directory=True)
 for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:shutil.copy2(BO/'effective-build'/n,R/n)
 for n in ['check_nro.py','e2_audit_09_isa.py','t1274_binary.py']:shutil.copy2(B/'scripts'/n,R/'scripts'/n)
 prior=json.loads((BO/'link-command.json').read_text());cmd=[x.replace(OLD,N) for x in prior['command']];write(O/'link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch'),clean_link=True))
 run(cmd,'run-link.log',R/'runtime/switch',os.environ|prior['env'])
 actual={p.name:sha(p) for p in D.glob('*.o')};assert actual.keys()==expected.keys();changed=[n for n in actual if actual[n]!=expected[n]];assert changed==['lift_overlay.o'],changed
 write(O/'objects.json',dict(reference108=expected,candidate=actual,changed=changed))
 E=D/(N+'-nx2.elf');NR=R/'dist'/(N+'.nro')
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs=[pool.submit(run,['python3',R/'scripts/check_nro.py',NR,E],'check_nro.log'),pool.submit(run,['python3',R/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(run,['python3',R/'scripts/t1274_binary.py',E,NR,O/'binary'],'binary.log')]
  for j in jobs:j.result()
 assert not json.loads((O/'isa.json').read_text())['prohibited'];assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
 archives=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
 a=archives(D/(N+'.map'));assert a==set(ref['archives'])
 for p in a:assert sha(p)==ref['archives'][p],p
 for p,h in ref['corpus'].items():assert sha(p)==h,p
 write(O/'payload.json',dict(archives=ref['archives'],corpus=ref['corpus'],changed_objects=changed,profiler='Unchanged effective 108 OFF; no transfer changes',CPU_accounting='Unchanged runtime and library, metrics OFF default'))
 write(O/'validation.json',dict(status='PASS',reference108_sha256=sha(B/'dist'/(OLD+'.nro')),NRO_sha256=sha(NR),check_nro=True,ISA=True,binary=True,presentation=json.loads((O/'presentation.json').read_text()),object_delta=changed,FTP=False,physical='PENDING'))
 print('112 LINK CHECK_NRO ISA PAYLOAD PRESENTATION PASS',flush=True)
if __name__=='__main__':main()
