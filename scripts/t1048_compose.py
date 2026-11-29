from pathlib import Path
import json,subprocess,shutil,os,shlex,hashlib
R=Path(__file__).resolve().parents[1]; B=Path('/home/icasula/e2-t1008-nro84'); P=Path('/mnt/v/masseffect/me1-sw2/out/t1030/7e81a204'); O=R/'out/t1048';O.mkdir(parents=True,exist_ok=True)
N='87-instrumentation-toggle-ME1';OLD='84-object-wakes-ME1';BD=B/'runtime/switch'/('build-'+OLD);D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
rec=json.loads((P/'receipt.json').read_text())
for n,v in rec['files'].items():assert sha(P/n)==v['sha256'],n
for p in BD.iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')}
for n in ['lift-gen','pd3-gen','codex-imports']:
 if not (R/'out'/n).exists():(R/'out'/n).symlink_to(B/'out'/n,target_is_directory=True)
prior=json.loads((B/'out/t1008/link-command.json').read_text());env=os.environ|prior['env'];cfg=[x.replace(OLD,N) for x in prior['command'] if '=' in x and not x.startswith('MAKE=')];cfg=[x for x in cfg if not x.startswith('VIDEOCORE_LIB=')]+['VIDEOCORE_LIB='+str(P/'libshadps4_videocore_sw2.a')]
plans=json.loads((P/'runtime/objects.json').read_text())
dry=subprocess.run(['make','-n','-B','-f',str(R/'runtime/switch/Makefile.runtime-lift'),*cfg,'runtime_lift.o'],cwd=D,env=env,text=True,capture_output=True,check=True)
c=next(shlex.split(l) for l in dry.stdout.splitlines() if l.startswith('aarch64-none-elf-gcc ') and ' -c ' in l)
c[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';plans=[x for x in plans if x['object']!='runtime_lift.o'];plans.append({'object':'runtime_lift.o','command':c})
commands=[]
for x in plans:
 c=[s.replace('/home/icasula/e1-t1024-instrumentation',str(R)).replace(str(B),str(R)).replace(OLD,N) for s in x['command']]
 for flag in ['-MF','-o']:
  if flag in c:c[c.index(flag)+1]=str(D/(x['object'] if flag=='-o' else x['object'][:-2]+'.d'))
 run(c,x['object']+'.log',D,env);commands.append(c)
assert sha(D/'sw_libc_shims.o')==before['sw_libc_shims.o']
cmd=[s.replace(OLD,N) for s in prior['command']];cmd=[('VIDEOCORE_LIB='+str(P/'libshadps4_videocore_sw2.a')) if s.startswith('VIDEOCORE_LIB=') else s for s in cmd]
(O/'link-command.json').write_text(json.dumps({'command':cmd,'env':prior['env'],'recompiled':commands},indent=2))
run(cmd,'run-link.log',R/'runtime/switch',env)
elf=D/(N+'-nx2.elf');nro=R/'dist'/(N+'.nro')
run(['python3','scripts/check_nro.py',str(nro),str(elf)],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',str(elf),str(O/'isa.json')],'isa.log')
(O/'objects.json').write_text(json.dumps({'base84':before,'candidate':{p.name:sha(p) for p in D.glob('*.o')}},indent=2))
print('PASS',sha(nro),nro.stat().st_size,flush=True)
