from pathlib import Path
import subprocess,json,hashlib,shutil,os,shlex
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1100-overlay');P=Path('/mnt/v/masseffect/me1-sw2/out/t1122/79246b6a');O=R/'out/t1127';O.mkdir(parents=True,exist_ok=True)
N='92-cpp-core-ME1';OLD='91-overlay-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
receipt=json.loads((P/'receipt.json').read_text())
for n,h in receipt['artifacts'].items():assert sha(P/n)==h,n
for n in ['runtime/switch/source/runtime_lift.c','runtime/switch/Makefile.runtime-lift','scripts/t22_check_two_core_corpus.py']:
 assert (R/n).read_bytes()==(P/'sources'/n).read_bytes(),n
for f in (P/'sources/runtime/switch/source').glob('lift_cpp_core*'):assert (R/'runtime/switch/source'/f.name).read_bytes()==f.read_bytes()
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')}
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
prior=json.loads((B/'out/t1100/link-command.json').read_text());env=os.environ|prior['env']
original=next(x.split('=',1)[1] for x in prior['command'] if x.startswith('SWITCH_CORPUS_RSP='))
rsp=O/'switch-corpus.rsp'
run(['python3',str(R/'tests/t1122/prepare_rsp.py'),'--package',str(P),'--input',original,'--output',str(rsp)],'prepare.log')
old=[Path(x) for x in shlex.split(Path(original).read_text())];new=[Path(x) for x in shlex.split(rsp.read_text())]
assert len(new)==466 and sum(x.name=='code_125.o' for x in new)==1
unchanged=[x.name for x,y in zip(old,new) if sha(x)==sha(y)];assert len(unchanged)==465
(O/'corpus-verification.json').write_text(json.dumps(dict(unchanged=unchanged,base={x.name:sha(x) for x in old},candidate={x.name:sha(x) for x in new}),indent=2))
env['T1122_CORPUS_RECEIPT']=str(rsp.with_suffix('.receipt.json'))
cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('SWITCH_CORPUS_RSP='+str(rsp)) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd];cmd.insert(-2,'T1122_CPP_LIB='+str(P/'switch/libt1122_cpp.a'))
cfg=[x for x in cmd if '=' in x and not x.startswith('MAKE=')]
dry=subprocess.run(['make','-n','-B','-f',str(R/'runtime/switch/Makefile.runtime-lift'),*cfg,'runtime_lift.o'],cwd=D,env=env,text=True,capture_output=True,check=True)
c=next(shlex.split(l) for l in dry.stdout.splitlines() if l.startswith('aarch64-none-elf-gcc ') and ' -c ' in l);c[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
for flag in ['-MF','-o']:
 if flag in c:c[c.index(flag)+1]=str(D/('runtime_lift.o' if flag=='-o' else 'runtime_lift.d'))
run(c,'runtime-build.log',D,env)
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env={k:env[k] for k in list(prior['env'])+['T1122_CORPUS_RECEIPT']},recompiled=c),indent=2))
assert not list(D.glob('*.elf')) and not list(D.glob('*.map'))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert before.keys()==after.keys() and {n for n in before if before[n]!=after[n]}=={'runtime_lift.o'}
(O/'objects.json').write_text(json.dumps(dict(base91=before,candidate=after),indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
print('LINK CHECK ISA COMPLETE',flush=True)
