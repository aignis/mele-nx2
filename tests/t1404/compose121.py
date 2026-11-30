from pathlib import Path
import json,hashlib,subprocess,shutil,os
R=Path('/home/icasula/e2-t1404-compose121');O=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared');B=O.parent/'t1373-compose119';W=Path('/home/icasula/e2-t1373-compose119');M=Path('/home/icasula/e2-t1404-merged');N='121-memory-recovery-ME1';C=O/'candidate-inputs'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def write(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
assert sha(O/'driver/lib/libouncevk.a')=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
shutil.copytree(M,C,dirs_exist_ok=True)
recipe=json.loads((C/'merged-receipt.json').read_text())
assert sha(C/'libshadps4_videocore_sw2.a')==recipe['archive_sha256']
for x in recipe['objects']:assert sha(C/x['member'])==x['sha256']
identity=json.loads((B/'identity-effective.json').read_text());D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
for f in (W/'runtime/switch/build-119-va-fixed-driver-ME1').iterdir():
 if f.is_file() and f.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copy2(f,D/f.name)
assert {f.name:sha(f) for f in D.glob('*.o')}==identity['runtime']

CHAIN=O.parent/'t1404-abort-chain';chain=json.loads((CHAIN/'receipt.json').read_text())
assert sha(R/'runtime/switch/source/lift_log_paths.c') in [chain['base_runtime_sha256'],chain['runtime_source_sha256']]
shutil.copytree(CHAIN,O/'abort-chain',dirs_exist_ok=True)
for name in ['lift_log_paths.c','lift_abnormal_exit.h']:shutil.copy2(CHAIN/'source'/name,R/'runtime/switch/source'/name)
for name in ['exit_hooks.cpp','lift_abnormal_exit.h']:shutil.copy2(CHAIN/'source'/name,C/'source'/name)
# Rebuild runtime hook from confirmed final source, replacing the stale object.
(D/'lift_log_paths.o').unlink()
cmd0=json.loads((CHAIN/'native/0-command.json').read_text());cmd0.insert(1,'-I'+str(R/'runtime/switch/source'));cmd0[cmd0.index('-c')+1]=str(R/'runtime/switch/source/lift_log_paths.c');cmd0[cmd0.index('-o')+1]=str(D/'lift_log_paths.o')
subprocess.run(cmd0,check=True);identity['runtime']['lift_log_paths.o']=sha(D/'lift_log_paths.o')
# Rebuild the returning capture with final merged headers.
cmd1=json.loads((CHAIN/'native/1-command.json').read_text());cmd1.insert(1,'-I'+str(C/'source'));cmd1[cmd1.index('-c')+1]=str(C/'source/exit_hooks.cpp');cmd1[cmd1.index('-o')+1]=str(C/'exit_hooks.cpp.o');cmd1[cmd1.index('-MF')+1]=str(C/'exit_hooks.cpp.o.d')
with (C/'exit_hooks.cpp.o.log').open('w') as f:subprocess.run(cmd1,stdout=f,stderr=f,check=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rDs',str(C/'libshadps4_videocore_sw2.a'),str(C/'exit_hooks.cpp.o')],check=True)
for row in recipe['objects']:
 if row['member']=='exit_hooks.cpp.o':row.update(command=cmd1,sha256=sha(C/'exit_hooks.cpp.o'))
recipe['archive_sha256']=sha(C/'libshadps4_videocore_sw2.a');(C/'merged-receipt.json').write_text(json.dumps(recipe,indent=2)+'\n')
write('abort-chain-integration.json',dict(package=str(CHAIN),commit=chain['commit'],runtime_command=cmd0,runtime_sha256=sha(D/'lift_log_paths.o'),exit_command=cmd1,exit_sha256=sha(C/'exit_hooks.cpp.o'),strong_capture=True))

for k in ['archives','corpus']:
 for path,h in identity[k].items():assert sha(path)==h,path
(R/'out').mkdir(exist_ok=True)
for n in ['lift-gen','pd3-gen','codex-imports']:
 if not (R/'out'/n).exists():(R/'out'/n).symlink_to(W/'out'/n,target_is_directory=True)
for n in ['runtime/switch/Makefile.runtime-lift','scripts/patch_replay_libgcc.py','scripts/t22_check_two_core_corpus.py']:shutil.copy2(W/n,R/n)
mf=R/'runtime/switch/Makefile.runtime-lift';mf.write_text(mf.read_text().replace(str(B/'driver'),str(O/'driver')))
identity['archives']={k.replace(str(B/'driver'),str(O/'driver')):v for k,v in identity['archives'].items()}
identity.update(task='T1404 (composici?n del 121)',archive_sha256=sha(C/'libshadps4_videocore_sw2.a'),recipe_sha256=sha(C/'merged-receipt.json'),reference119_sha256=sha(B/'119-va-fixed-driver-ME1.nro'),candidate_commit='dec696db + df90b8c + 3f378d7 + dbaaa60a; coordinated exits',snapshot='NOT_USED',FTP=False)
write('identity-prepared.json',identity);shutil.copy2(B/'reused-checks.json',O/'reused-checks.json')
prior=json.loads((B/'link-command.json').read_text());cmd=[s.replace('119-va-fixed-driver-ME1',N).replace(str(B/'candidate-inputs'),str(C)) for s in prior['command']]
flags=json.loads((O/'admission-delta/receipt.json').read_text())['link_flags']
print('link args',str(cmd),flush=True)
mf.write_text(mf.read_text()+'\nLDFLAGS += '+' '.join(flags)+'\n')
write('link-command.json',dict(command=cmd,env=prior['env'],cwd=str(R/'runtime/switch')))
with (O/'run-link.log').open('w') as f:subprocess.run(cmd,cwd=R/'runtime/switch',env=os.environ|prior['env'],stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
