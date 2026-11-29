"""Compose sealed NRO84 plus only the two indexed-dispatch runtime objects."""
from pathlib import Path
import os,subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t1173';B=Path('/home/icasula/e2-t1008-nro84');NAME='100-hle-indexed-ME1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
O.mkdir(parents=True,exist_ok=True)
prior=B/'runtime/switch/build-84-object-wakes-ME1';build=R/'runtime/switch'/('build-'+NAME);build.mkdir(exist_ok=True)
for p in prior.iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,build/p.name)
for n in ['lift-gen','pd3-gen','codex-imports']:
 if not (R/'out'/n).exists():(R/'out'/n).symlink_to(B/'out'/n,target_is_directory=True)
for n in ['sw_libc_shims.o','sw_libc_shims.c','lift_dispatch.o']:(build/n).unlink(missing_ok=True)
d=json.loads((B/'out/t1008/link-command.json').read_text());d['command']=[x.replace('84-object-wakes-ME1',NAME) for x in d['command']]
d['command'][1]=d['command'][1].replace(' -o lift_dispatch.o','').replace(' -o sw_libc_shims.o','')
(O/'build-command.json').write_text(json.dumps(d,indent=2)+'\n');env=os.environ.copy();env.update(d['env'])
before={p.name:sha(p) for p in prior.glob('*.o')};assert len(before)==61
with (O/'run-build.log').open('w') as log:subprocess.run(d['command'],cwd=R/'runtime/switch',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
after={p.name:sha(p) for p in build.glob('*.o')};assert set(before)==set(after)
changed=sorted(n for n in before if before[n]!=after[n]);assert changed==['lift_dispatch.o','sw_libc_shims.o'],changed
elf=build/(NAME+'-nx2.elf');nro=R/'dist'/(NAME+'.nro')
for script,args,log in [('scripts/check_nro.py',[nro,elf],'check-nro.log'),('scripts/e2_audit_09_isa.py',[elf,O/'isa.json'],'isa.log')]:
 with (O/log).open('w') as f:subprocess.run(['python3',str(R/script),*map(str,args)],cwd=R,stdout=f,stderr=subprocess.STDOUT,check=True)
receipt=dict(base='f3d2e32ab',integration_start='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',adapted_from='9634bfc4a',FAST_HLE=1,tier2=0,changed=changed,unchanged=59,before=before,after=after,nro=dict(path=str(nro),bytes=nro.stat().st_size,sha256=sha(nro)),elf=dict(path=str(elf),sha256=sha(elf)),FTP=False,physical=False)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('COMPOSE CHECK_NRO ISA PASS',receipt['nro'],flush=True)
