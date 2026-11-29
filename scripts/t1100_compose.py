from pathlib import Path
import subprocess,json,hashlib,shutil,os,shlex
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1062-nro89');P=R/'out/t1100';O=R/'out/t1100';O.mkdir(parents=True,exist_ok=True)
N='91-overlay-ME1';OLD='89-shader-input-capture-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1062/objects.json').read_text())['candidate']
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
# Only backend member changes relative to sealed89 library.
shutil.copyfile(B/'out/t1059/libshadps4_videocore_sw2.a',O/'libshadps4_videocore_sw2.a')
c=json.loads(Path('/home/icasula/e4-t1085-overlay/out/t1100/backend.cpp.o.json').read_text())
shutil.copytree(B/'out/t1059/tree',O/'tree',dirs_exist_ok=True,symlinks=True)
shutil.copyfile(R/'renderer/switch_videocore/include/t8_fps_hud.h',O/'tree/t8_fps_hud.h')
c=[x.replace('/home/icasula/e4-t1085-overlay',str(R)).replace(str(B/'out/t1059/tree'),str(O/'tree')) for x in c]
run(c,'backend-build.log')
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(O/'libshadps4_videocore_sw2.a'),str(O/'backend.cpp.o')],'archive.log')
prior=json.loads((B/'out/t1062/link-command.json').read_text());env=os.environ|prior['env'];cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(P/'libshadps4_videocore_sw2.a')) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
cfg=[x for x in cmd if '=' in x and not x.startswith('MAKE=')]
commands=[]
for obj in ['lift_overlay.o']:
 dry=subprocess.run(['make','-n','-B','-f',str(R/'runtime/switch/Makefile.runtime-lift'),*cfg,obj],cwd=D,env=env,text=True,capture_output=True,check=True)
 c=next(shlex.split(l) for l in dry.stdout.splitlines() if l.startswith('aarch64-none-elf-gcc ') and ' -c ' in l);c[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
 for flag in ['-MF','-o']:
  if flag in c:c[c.index(flag)+1]=str(D/(obj if flag=='-o' else obj[:-2]+'.d'))
 run(c,obj+'.log',D,env);commands.append(c)
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env'],recompiled=commands),indent=2))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert {n for n in before if before[n]!=after[n]}=={'lift_overlay.o'}
(O/'objects.json').write_text(json.dumps(dict(base87=before,candidate=after),indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
print('LINK CHECK PASS',flush=True)
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
q=json.loads(Path('/home/icasula/e2-t1049-nro88/out/t1049/qemu-command.json').read_text());q['command']=[x.replace('/home/icasula/e2-t1049-nro88/out/t1049',str(O)).replace('E2 T992 pair inherited CPU-HLE control','E2 T1098 (diagnostico GPU persistente) inherited CPU-HLE control') for x in q['command']]
(O/'qemu-command.json').write_text(json.dumps(q,indent=2));run(q['command'],'qemu-run.log');print('COMPLETE',flush=True)
