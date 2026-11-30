from pathlib import Path
import subprocess,json,hashlib,shutil,os,shlex,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1214';B=Path('/home/icasula/e2-t1008-nro84');OLD='84-object-wakes-ME1';BD=B/'runtime/switch'/('build-'+OLD)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(c,n,cwd=R,env=None):
 with n.open('w') as f:subprocess.run([str(x) for x in c],cwd=cwd,env=env,stdout=f,stderr=f,check=True)
def main():
 prior=json.loads((B/'out/t1008/link-command.json').read_text());expected=json.loads((B/'out/t1008/objects.json').read_text())['candidate'];changed=['guest_context.o','runtime_lift.o','lift_threads.o','bare_guest_call.o','lift_session.o']
 for num,mode in [(104,'off'),(105,'on')]:
  n=f'{num}-profiler-{mode}-ME1';v=O/mode;d=R/'runtime/switch'/('build-'+n);assert not (d/(n+'-nx2.elf')).exists();d.mkdir(exist_ok=True)
  for p in BD.iterdir():
   if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,d/p.name)
  before={p.name:sha(p) for p in d.glob('*.o')};assert before==expected
  for obj in changed:shutil.copy2(O/'runtime'/obj,d/obj)
  # Every effective runtime object was deliberately selected; never silently compile integration HEAD sources.
  cmd=[x.replace(OLD,n) for x in prior['command']]
  cmd=[('SWITCH_CORPUS_RSP='+str(O/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
  cmd+=['T1214_PROFILER_LIB='+str(v/'libguest_profiler_switch.a')]
  env=os.environ|prior['env'];env['T1214_CORPUS_MANIFEST']='/mnt/v/masseffect/me1-sw2/out/t1205/utility/corrected-manifest.json';write(v/'link-command.json',dict(command=cmd,env={k:env[k] for k in list(prior['env'])+['T1214_CORPUS_MANIFEST']},clean_link=True,integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa'))
  assert not (R/'runtime/switch'/(n+'.elf')).exists()
  run(cmd,v/'run-link.log',R/'runtime/switch',env)
  after={p.name:sha(p) for p in d.glob('*.o')};assert before.keys()==after.keys();actual=sorted(x for x in before if before[x]!=after[x]);assert actual==sorted(changed),actual
  for obj in changed:assert after[obj]==sha(O/'runtime'/obj)
  assert after['lift_nro_io.o']==expected['lift_nro_io.o']
  write(v/'objects.json',dict(base84=before,candidate=after,changed=actual,unchanged=len(before)-len(actual)))
  run(['python3',R/'scripts/check_nro.py',R/'dist'/(n+'.nro'),d/(n+'-nx2.elf')],v/'check_nro.log')
  run(['python3',R/'scripts/e2_audit_09_isa.py',d/(n+'-nx2.elf'),v/'isa.json'],v/'isa.log')
  assert not json.loads((v/'isa.json').read_text())['prohibited']
  # Archive set must equal exact84 plus one isolated profiler library.
  archives=lambda t:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',t))
  mp=next(d.glob('*.map'));old=archives(next(BD.glob('*.map')).read_text());new=archives(mp.read_text());assert new==old|{str(v/'libguest_profiler_switch.a')},(new-old,old-new)
  write(v/'payload.json',dict(runtime=after,corpus=json.loads((O/'corpus-manifest.json').read_text()),archives={a:sha(a) for a in sorted(new)},base84_archives=sorted(old),map_sha256=sha(mp),nro_sha256=sha(R/'dist'/(n+'.nro')),elf_sha256=sha(d/(n+'-nx2.elf')),configuration=json.loads((v/'configuration.json').read_text()),QEMU=json.loads((O/'qemu/receipt.json').read_text()),review='PENDING joint review',physical='PENDING',FTP=False))
  print(n,'CLEAN LINK CHECK ISA PAYLOAD PASS',flush=True)
if __name__=='__main__':main()
