from pathlib import Path
import subprocess,hashlib,json,shutil,os,time
R=Path('/home/icasula/e1-spin-fastpath/src');V=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/build/t1659-probe-selfcheck');O=V/'out/132b-cpu-memory-selfcheck-prepared';I=V/'out/cpu132-selfcheck-fix';B=V/'out/132-cpu-memory-probe-prepared';T='132b-cpu-memory-selfcheck'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,r):(O/n).write_text(json.dumps(r,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=W,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
W.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
c=read(I/'compose-recipe.json');assert c['commit']=='5ea8137c5618220e522e2f9b6e0610ea368d8330'
mc=subprocess.check_output(['git','-C',str(R),'rev-parse','integration/me1'],text=True).strip();assert mc=='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707'
producer=dict(repo=str(R),integration_commit=mc,head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch=subprocess.check_output(['git','-C',str(R),'branch','--show-current'],text=True).strip(),status=subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True))
for src,dst in [('runtime/switch/Makefile.runtime-lift','Makefile.runtime-lift'),('scripts/patch_replay_libgcc.py','patch_replay_libgcc.py'),('scripts/check_nro.py','check_nro.py')]:
 (W/dst).write_bytes(subprocess.check_output(['git','-C',str(R),'show',mc+':'+src]))
# Preserve standalone composition already used for 132: only two OFILES, no guest.
link=read(B/'link-command.json');old=read(B/'receipt.json')
for n in (T+'.elf',T+'.nro',T+'-nx2.elf'):assert not (W/n).exists(),'clean link required'
for obj in c['objects']:
 p=I/obj['name'];assert sha(p)==obj['sha256'];shutil.copy2(p,W/p.name)
for src in c['sources']:
 p=I/'source'/Path(src['path']).name;assert sha(p)==src['sha256']==src['blob_sha256']
# Frozen inherited archive bytes; do not claim source provenance for any archive.
for p,h in old['effective_archives'].items():assert sha(p)==h,p
cmd=link['command'].copy();oldbuild=link['cwd']
cmd=[x.replace(oldbuild,str(W)).replace('132-cpu-memory-probe',T) for x in cmd]
env=os.environ.copy();env.update(link['env']);env['TMPDIR']='/tmp/me1-build/t1663';Path(env['TMPDIR']).mkdir(parents=True,exist_ok=True)
assert ' -c ' not in ' '.join(cmd)
# Isolated run-link wrapper. The standalone command is the recorded 132 adaptation
# of integration/me1's specs/ARCH/LIBS; no active producer Makefile is evaluated.
import shlex
(W/'Makefile.run-link').write_text('.PHONY: run-link\nrun-link:\n\t'+shlex.join(cmd)+'\n')
dump('link-command.json',dict(command=cmd,cwd=str(W),env=link['env'],integration=producer,reference='out/132-cpu-memory-probe-prepared/link-command.json',isolated_makefile_sha256=sha(W/'Makefile.runtime-lift')))
run(['make','-f','Makefile.run-link','-n','run-link'],'link-dry-run.log');assert ' -c ' not in (O/'link-dry-run.log').read_text()
run(['make','-f','Makefile.run-link','run-link'],'run-link.log')
run(['python3',str(W/'patch_replay_libgcc.py'),str(W/(T+'.elf')),str(W/(T+'-nx2.elf'))],'runtime-patch.log')
run(['/opt/devkitpro/tools/bin/nacptool','--create','CPU memory selfcheck 132b','me1-sw2','1.0',str(W/(T+'.nacp'))],'nacp.log')
run(['/opt/devkitpro/tools/bin/elf2nro',str(W/(T+'-nx2.elf')),str(W/(T+'.nro')),'--nacp='+str(W/(T+'.nacp'))],'elf2nro.log')
run(['python3',str(W/'check_nro.py'),str(W/(T+'.nro')),str(W/(T+'-nx2.elf'))],'check_nro.log')
for obj in c['objects']:assert sha(W/obj['name'])==obj['sha256']
for p,h in old['effective_archives'].items():assert sha(p)==h,p
run(['/opt/devkitpro/tools/bin/elf2nro',str(W/(T+'-nx2.elf')),str(W/'reconverted.nro'),'--nacp='+str(W/(T+'.nacp'))],'reconvert.log');assert sha(W/'reconverted.nro')==sha(W/(T+'.nro'))
for ext in ['.elf','-nx2.elf','.nro','.nacp','.map']:shutil.copy2(W/(T+ext),O/(T+ext))
shutil.copy2(I/'compose-recipe.json',O/'input-compose-recipe.json')
(O/'configs/off').mkdir(parents=True,exist_ok=True);(O/'configs/off/me1-cpu-memory-probe.cfg').write_bytes(b'0\n')
v=dict(task='T1663 (sonda con autocomprobacion)',status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',producer=producer,object_source_commit=c['commit'],objects_recompiled=0,new_objects=c['objects'],sources=c['sources'],inherited_archives=dict(status='conservados por hash, sin acreditar',files=old['effective_archives']),global_provenance='NOT_ACCREDITED',functional_tests=c['tests'],cooperative_deadline_seconds=45,hard_timeout=False,external_blocking_limit='Driver, IPC, SD, destruction and console calls may not return; no concurrent destruction or _Exit. This is not attributed as cause of the earlier exit.',off_default=True,activation='sdmc:/switch/me1-cpu-memory-probe.cfg exactly 31 0a',ELF_to_NRO_exact=True,review='PENDING',ISA='PENDING',FTP=False,physical='NOT_RUN',reachability='PENDING_STATIC_CHECK')
for k,p in [('NRO',O/(T+'.nro')),('ELF',O/(T+'-nx2.elf')),('ELF_unpatched',O/(T+'.elf'))]:v[k]=dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
v['build_id_nro']=(O/(T+'.nro')).read_bytes()[0x40:0x60].hex()
dump('verification.json',v);print('LINK CHECK_NRO PASS',v['NRO'],flush=True)
