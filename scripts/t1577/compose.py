from pathlib import Path
import hashlib,json,subprocess,os,shutil,sys
W=Path(__file__).resolve().parents[2];P=Path('/mnt/v/masseffect/me1-sw2/out');I=P/'132-cpu-memory-probe';O=P/'132-cpu-memory-probe-prepared';O.mkdir(exist_ok=True)
T='132-cpu-memory-probe';D=P/'t1373-compose119/driver';B=W/'runtime/switch/build-132-standalone';B.mkdir(exist_ok=True)
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def read(f):return json.loads(Path(f).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
r=read(I/'compose-recipe.json');v=read(P/'ouncevk-profile-check/verification.json')
for row in r['driver_files']:assert sha(D/row['path'])==row['sha256'],row['path']
a=D/'lib/libouncevk.a';b=P/Path(v['linked_ouncevk_archive']).relative_to('out');assert sha(a)==sha(b)==v['linked_ouncevk_sha256']
dump('driver-comparison.json',dict(driver_proposed=str(a),driver_effective128=str(b),sha256=sha(a),archives_byte_identical=True,manifest_files_verified=len(r['driver_files']),differences=[]))
objects={}
for f,h in [(Path(r['object']),r['object_sha256']),(Path(r['harness']['object']),r['harness']['sha256'])]:
 assert sha(f)==h;shutil.copy2(f,B/f.name);objects[f.name]=h
assert len(list(B.glob('*.o')))==2
runtime=Path('/mnt/v/masseffect/me1-sw2/out/t1417-unwinder-nosve/libgcc.a')
inputs=[a,runtime,Path('/opt/devkitpro/libounce/lib/libnx.a'),Path('/opt/devkitpro/portlibs/switch2/lib/libkaihen.a')]
dump('selected-inputs.json',dict(objects=objects,archives={str(f):sha(f) for f in inputs},base_commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip(),guest=False))
elf=B/(T+'.elf');assert not elf.exists() or '--finish-linked' in sys.argv,'clean link required'
env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro'
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-specs=/opt/devkitpro/libnx/switch.specs','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-g','-Wl,-Map,'+str(B/(T+'.map')),*[str(B/n) for n in objects],'-Wl,--undefined=_Unwind_RaiseException',str(runtime),'-L'+str(D/'lib'),'-L/opt/devkitpro/libounce/lib','-L/opt/devkitpro/libnx/lib','-L/opt/devkitpro/portlibs/switch2/lib','-lkaihen','-lvulkan','-lnx','-o',str(elf)]
dump('link-command.json',dict(command=cmd,cwd=str(B),env=dict(DEVKITPRO='/opt/devkitpro')))
if '--finish-linked' not in sys.argv:
 with (O/'run-link.log').open('w') as log:subprocess.run(cmd,cwd=B,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
patched=B/(T+'-nx2.elf')
with (O/'runtime-patch.log').open('w') as log:subprocess.run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(elf),str(patched)],stdout=log,stderr=subprocess.STDOUT,check=True)
for n in objects:assert sha(B/n)==objects[n]
subprocess.run(['/opt/devkitpro/tools/bin/nacptool','--create','CPU memory probe 132','me1-sw2','1.0',str(B/(T+'.nacp'))],check=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(patched),str(B/(T+'.nro')),'--nacp='+str(B/(T+'.nacp'))],check=True)
shutil.copy2(patched,O/patched.name)
for ext in ['elf','nro','map','nacp']:shutil.copy2(B/(T+'.'+ext),O/(T+'.'+ext))
with (O/'check_nro.log').open('w') as log:subprocess.run(['python3',str(W/'scripts/check_nro.py'),str(O/(T+'.nro')),str(O/(T+'-nx2.elf'))],stdout=log,stderr=subprocess.STDOUT,check=True)
dump('receipt.json',dict(task='T1577 (sonda copias CPU)',link='PASS',check_nro='PASS',guest=False,objects_recompiled=0,review='PENDING',ISA='PENDING',FTP=False,artifacts={T+'.'+e:dict(bytes=(O/(T+'.'+e)).stat().st_size,sha256=sha(O/(T+'.'+e))) for e in ['nro','elf','map','nacp']}))
print('LINK CHECK_NRO PASS',flush=True)
