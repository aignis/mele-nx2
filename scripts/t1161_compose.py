from pathlib import Path
import subprocess,json,hashlib,shutil,os,tempfile
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1149-slm-probe');S=Path('/mnt/v/masseffect/me1-sw2/out/t1159-diagnosis');O=R/'out/t1161';O.mkdir(parents=True,exist_ok=True)
N='98-slm-control-diagnostic-ME1';OLD='97-slm-probe-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
assert shutil.disk_usage('/mnt/c').free>20*1024**3
receipt=json.loads((S/'receipt.json').read_text());manifest=json.loads((S/'manifest.json').read_text())
for n,h in manifest['files'].items():assert sha(S/n)==h['sha256'] and (S/n).stat().st_size==h['bytes'],n
assert receipt['source_commit']=='41bae74f732f230c0cc79a8b8d5061e66d91f118' and receipt['arm_B_disabled']
base=json.loads((B/'out/t1149-compose/input-receipt.json').read_text())
lib=S/'libshadps4_videocore_sw2.a';assert sha(lib)==receipt['library_sha256']
with tempfile.TemporaryDirectory(dir=O) as tmp:
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',str(lib)],'archive.log',Path(tmp));members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert members==receipt['members'] and len(members)==189 and members.keys()==base['members'].keys()
changed=sorted(n for n in members if members[n]!=base['members'][n]);assert changed==['t1149_hooks.o','t1149_native.o']==sorted(receipt['changed_from97'])
for n in ['hooks.cpp','hooks.h','native.cpp','wrappers.cpp','modules.h','oracle.h','trial.h']:assert (R/'renderer/switch_videocore/slm'/n).read_bytes()==(S/'sources/slm'/n).read_bytes()
assert sha(R/'runtime/switch/source/ouncevk_channel_tap.c')==receipt['tap_source_sha256']==base['tap_source_sha256']
assert not subprocess.check_output(['git','diff','3f4c6372','HEAD','--','runtime'],cwd=R,text=True)
driver=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a');assert sha(driver)==receipt['driver_sha256']
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1149-compose/objects.json').read_text())['candidate']
assert sha(D/'ouncevk_channel_tap.o')==receipt['tap_object_sha256']==sha(S/'ouncevk_channel_tap.o')
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
shutil.copyfile(lib,O/lib.name);shutil.copyfile(S/'receipt.json',O/'input-receipt.json')
prior=json.loads((B/'out/t1149-compose/link-command.json').read_text());env=os.environ|prior['env'];cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(O/lib.name)) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
assert 'ME1_T1149_SLM_PROBE=1' in cmd
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env']),indent=2))
assert not list(D.glob('*.elf')) and not list(D.glob('*.map'))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert before==after and sha(driver)==receipt['driver_sha256']
(O/'objects.json').write_text(json.dumps(dict(base97=before,candidate=after),indent=2))
original=Path(next(x.split('=',1)[1] for x in cmd if x.startswith('SWITCH_CORPUS_RSP=')));generated=next((R/'out').glob(N+'-objects-*.rsp'));assert generated.read_bytes()==original.read_bytes()
coverage=json.loads((S/'host-tests.json').read_text())['coverage'];assert coverage['sanitized_hooks']==11 and coverage['actual_tap_veto']==1
regression=json.loads((S/'regression-commands.json').read_text());assert all(t['rc']==0 for t in regression)
assert all(any('PASS pinned batch '+case in row['stdout'] and 'real sends 0' in row['stdout'] and 'sticky veto' in row['stdout'] for row in regression) for case in ['head','tail'])
# Record the exact narrow change; source and object identity tie it to validated producer inputs.
hooks=(R/'renderer/switch_videocore/slm/hooks.cpp').read_text();native=(R/'renderer/switch_videocore/slm/native.cpp').read_text()
assert 'EventLocked(10,va,bytes,scope,-30);Fault(30);return nullptr;' in hooks
assert "if(b[0]=='B')Abort(\"T1159 arm B disabled\",-1);" in native
assert 'void Stop(){if(Active()&&!Good())return;' in hooks
v=dict(task='T1161 (diagnostico del control SLM)',source=receipt['source_commit'],base97='3f4c6372',changed_members=changed,unchanged_members=187,runtime_unchanged=len(before),tap_unchanged=True,cpp=False,B_rejected=True,unresolved_event=dict(kind=10,a='VA',b='bytes',c='scope: 1 GPFIFO, 2 QMD, 3 native program',result=-30,policy='record then fault and return null; no read or fallback'),corpus_sha256=sha(original),library_sha256=sha(lib),driver_sha256=sha(driver),reused_tests=coverage,reused_composer_regression='pinned original batch/arena/semaphore + real tap, head/tail, ASan/UBSan; both zero real sends and sticky veto',free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(v,indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
print('LINK CHECK ISA PASS',flush=True)
