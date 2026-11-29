from pathlib import Path
import subprocess,json,hashlib,shutil,os,tempfile
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1161-slm-control');S=Path('/mnt/v/masseffect/me1-sw2/out/t1167');O=R/'out/t1167-compose';O.mkdir(parents=True,exist_ok=True)
N='99-slm-control-ME1';OLD='98-slm-control-diagnostic-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
assert shutil.disk_usage('/mnt/c').free>20*1024**3
assert subprocess.check_output(['git','rev-parse','integration/me1'],cwd=R,text=True).strip()=='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa'
receipt=json.loads((S/'receipt.json').read_text());gate=json.loads((S/'gate-receipt.json').read_text())
for task in ['t1166','t1167']:
 root=S.parent/task;m=json.loads((root/'manifest.json').read_text())
 for n,h in m['files'].items():
  expected=h['sha256'] if isinstance(h,dict) else h
  assert sha(root/n)==expected,n
assert receipt['source_commit']=='bc620ea1712f5dc371616618896f57bb5d53856e' and receipt['arm_B_disabled']
assert gate['status']=='PASS host and lavapipe only' and gate['candidate_library_sha256']==receipt['library_sha256']
assert sha(S/'receipt.json')==gate['candidate_receipt_sha256']
assert gate['instrumented_host']['callback_sends']==gate['instrumented_host']['submits']==1
assert gate['instrumented_host']['limit']==33554432 and gate['horizon']['status']=='PENDING'
base=json.loads((B/'out/t1161/input-receipt.json').read_text());lib=S/'libshadps4_videocore_sw2.a';assert sha(lib)==receipt['library_sha256']
with tempfile.TemporaryDirectory(dir=O) as tmp:
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',str(lib)],'archive.log',Path(tmp));members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert members==receipt['members'] and len(members)==190
added=sorted(members.keys()-base['members'].keys());removed=sorted(base['members'].keys()-members.keys());changed=sorted(n for n in base['members'] if members.get(n)!=base['members'][n])
assert added==['t1149_arena.o'] and not removed and changed==['t1149_hooks.o','t1149_native.o','t1149_wrappers.o']
for n,h in receipt['files'].items():assert sha(R/'renderer/switch_videocore/slm'/n)==h,n
assert not subprocess.check_output(['git','diff','8ce74e7c','--','runtime'],cwd=R,text=True)
driver=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a');assert sha(driver)==receipt['driver_sha256']
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1161/objects.json').read_text())['candidate']
assert sha(D/'ouncevk_channel_tap.o')==receipt['tap_object_sha256']==sha(S/'ouncevk_channel_tap.o')
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(Path('/home/icasula/e2-t1149-slm-probe/out')/n,target_is_directory=True)
shutil.copyfile(lib,O/lib.name);shutil.copyfile(S/'receipt.json',O/'input-receipt.json')
prior=json.loads((B/'out/t1161/link-command.json').read_text());env=os.environ|prior['env'];cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(O/lib.name)) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env']),indent=2))
assert not list(D.glob('*.elf')) and not list(D.glob('*.map'))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert before==after and sha(driver)==receipt['driver_sha256']
(O/'objects.json').write_text(json.dumps(dict(base98=before,candidate=after),indent=2))
original=Path(next(x.split('=',1)[1] for x in cmd if x.startswith('SWITCH_CORPUS_RSP=')));generated=next((R/'out').glob(N+'-objects-*.rsp'));assert generated.read_bytes()==original.read_bytes()
v=dict(task='T1167 (control SLM con arena)',base98='8ce74e7c51bb4364f6de93dee1f68f0b7957ec46',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',producer='/home/icasula/e1-spin-fastpath/src',inputs=['06ef47b05','bc620ea17'],changed_members=changed,added_members=added,removed_members=removed,unchanged_members=186,runtime_unchanged=len(before),tap_unchanged=True,cpp=False,B_rejected=True,limit=33554432,sticky_veto=True,corpus_sha256=sha(original),library_sha256=sha(lib),driver_sha256=sha(driver),gate=gate,free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(v,indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
print('LINK CHECK PASS; ISA starting',flush=True)
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
print('LINK CHECK ISA PASS',flush=True)
