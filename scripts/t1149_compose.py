from pathlib import Path
import subprocess,json,hashlib,shutil,os,tempfile
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1144-dispatch-journal');S=Path('/mnt/v/masseffect/me1-sw2/out/t1149');O=R/'out/t1149-compose';O.mkdir(parents=True,exist_ok=True)
N='97-slm-probe-ME1';OLD='96-dispatch-journal-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run(c,cwd=cwd,env=env,stdout=f,stderr=f,check=True)
assert shutil.disk_usage('/mnt/c').free>20*1024**3
receipt=json.loads((S/'receipt.json').read_text());manifest=json.loads((S/'manifest.json').read_text())
for n,h in manifest['files'].items():assert sha(S/n)==h,n
assert receipt['source_commit'].startswith('6aeb25d3')
base=json.loads((B/'out/t1144/input-receipt.json').read_text());assert base['library_sha256']==receipt['base96_library_sha256']
lib=S/'libshadps4_videocore_sw2.a';assert sha(lib)==receipt['library_sha256']
with tempfile.TemporaryDirectory(dir=O) as tmp:
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',str(lib)],'archive.log',Path(tmp));members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert members==receipt['members'] and len(members)==189
changed=[n for n in base['members'] if members[n]!=base['members'][n]];added=sorted(set(members)-set(base['members']))
assert changed==['src__video_core__renderer_vulkan__vk_instance.cpp.o']
assert set(added)=={'t1149_hooks.o','t1149_wrappers.o','t1149_native.o'}
for n in ['hooks.cpp','hooks.h','native.cpp','wrappers.cpp','modules.h','oracle.h','trial.h']:assert (R/'renderer/switch_videocore/slm'/n).read_bytes()==(S/'source'/n).read_bytes()
assert sha(R/'runtime/switch/source/ouncevk_channel_tap.c')==receipt['tap_source_sha256']
driver=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a');assert sha(driver)==receipt['driver_sha256']
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1144/objects.json').read_text())['candidate']
shutil.copyfile(S/'ouncevk_channel_tap.o',D/'ouncevk_channel_tap.o');assert sha(D/'ouncevk_channel_tap.o')==receipt['tap_object_sha256']
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
shutil.copyfile(lib,O/lib.name);shutil.copyfile(S/'receipt.json',O/'input-receipt.json')
prior=json.loads((B/'out/t1144/link-command.json').read_text());env=os.environ|prior['env'];cmd=[x.replace(OLD,N) for x in prior['command']];cmd=[('VIDEOCORE_LIB='+str(O/lib.name)) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd];cmd.insert(-2,'ME1_T1149_SLM_PROBE=1')
(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env']),indent=2))
assert not list(D.glob('*.elf')) and not list(D.glob('*.map'))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert [n for n in before if before[n]!=after[n]]==['ouncevk_channel_tap.o']
assert sha(driver)==receipt['driver_sha256']
(O/'objects.json').write_text(json.dumps(dict(base96=before,candidate=after),indent=2))
original=Path(next(x.split('=',1)[1] for x in cmd if x.startswith('SWITCH_CORPUS_RSP=')))
generated=next((R/'out').glob(N+'-objects-*.rsp'));assert generated.read_bytes()==original.read_bytes()
coverage=json.loads((S/'host-validation/result.json').read_text())['coverage'];assert coverage['sanitized_hooks']==11 and coverage['actual_tap_veto']==1
v=dict(task='T1149 (sonda de memoria privada)',source=receipt['source_commit'],base96='23b259df',changed_members=changed,added_members=added,unchanged_members=185,runtime_unchanged=60,runtime_changed=['ouncevk_channel_tap.o'],cpp=False,corpus_sha256=sha(original),library_sha256=sha(lib),driver_sha256=sha(driver),reused_tests=coverage,free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(v,indent=2))
run(['python3','scripts/check_nro.py',str(R/'dist'/(N+'.nro')),str(D/(N+'-nx2.elf'))],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',str(D/(N+'-nx2.elf')),str(O/'isa.json')],'isa.log')
print('LINK CHECK ISA PASS',flush=True)
