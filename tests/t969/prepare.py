"""Link T969 with precisely one object replacement; no compilation or devices."""
import copy,hashlib,json,shutil,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t969';O.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
before=shutil.disk_usage('/mnt/c').free;assert before>=20_000_000_000
M=Path('/home/icasula/e2-t897-equivalence/out/t935/build.json');base=json.loads(M.read_text())
T=Path('/home/icasula/e2-t897-equivalence/out/t945/receipt.json');transfer=json.loads(T.read_text())
D=Path('/home/icasula/e1-t933-game-root/out/t933/delivery');C=Path('/home/icasula/e1-t945-thor-paths/out/t945');fix=json.loads((C/'receipt.json').read_text())
assert fix['commit']=='e5120c7dc9459469cd50964f5308e881d8c0b0e8'
assert fix['FAST_HLE']==1 and base['corpus_count']==466
expected='b38627a54c60c3c211ec7e73dbc828bc0585aa3063264806a1d6391a1c256274'
assert base['binary_sha256']==transfer['preserved']['ELF']==sha(base['binary'])==expected
for x in fix['delivery']:assert sha(x['path'])==x['sha256'],x['path']
cmd=json.loads((D/'commands.json').read_text())[1]['command'];original=list(cmd)
objects=[x for x in cmd if x.endswith('.o')]
assert len(objects)==len(set(objects))==517
assert set(objects)=={x['path'] for x in base['objects']}
# Verify all frozen inputs, not only the changed object.
for x in base['objects']:assert sha(x['path'])==x['sha256'],x['path']
old=D/'build/sw_libc_shims.o';new=C/'delivery/sw_libc_shims.o'
exe=O/'lift-host-t969';mp=O/'link.map'
cmd=[str(new) if x==str(old) else str(exe) if x==str(D/'lift-host-t933') else '-Wl,-Map='+str(mp) if x.startswith('-Wl,-Map=') else x for x in cmd]
assert [(a,b) for a,b in zip(original,cmd) if a!=b]==[('-Wl,-Map='+str(D/'link.map'),'-Wl,-Map='+str(mp)),(str(D/'lift-host-t933'),str(exe)),(str(old),str(new))]
save(O/'link-command.json',dict(command=cmd,cwd=str(O)))
with (O/'link.log').open('w') as log:subprocess.run(cmd,cwd=O,stdout=log,stderr=subprocess.STDOUT,check=True)
header=subprocess.check_output(['aarch64-linux-gnu-readelf','-h','-l',exe],text=True)
assert 'AArch64' in header and 'EXEC (Executable file)' in header and 'INTERP' not in header
(O/'elf-header.txt').write_text(header)
# No input was changed by the linker; the base manifest remains an immutable reference.
for x in base['objects']:assert sha(x['path'])==x['sha256'],x['path']
manifest=copy.deepcopy(base);manifest.update(task='T969',binary=str(exe),binary_sha256=sha(exe),parent_manifest=str(M),parent_manifest_sha256=sha(M),control_binary_sha256=expected,patch_commit=fix['commit'],FAST_HLE=1,game_execution='NOT_RUN',game_root=transfer['original_automation_receipt']['game_root'],source_root=str(R),link_command=str(O/'link-command.json'))
for x in manifest['objects']:
 if x['path']==str(old):x.update(path=str(new),sha256=sha(new))
manifest['source_substitution']=dict(versioned_patch=dict(path=str(R/'runtime/host/host_libc_patch.sed'),sha256=sha(R/'runtime/host/host_libc_patch.sed')),generated_source=dict(old_path=str(D/'build/sw_libc_shims.c'),old_sha256=sha(D/'build/sw_libc_shims.c'),new_path=str(C/'delivery/sw_libc_shims.c'),new_sha256=sha(C/'delivery/sw_libc_shims.c')),object=dict(old_path=str(old),old_sha256=sha(old),new_path=str(new),new_sha256=sha(new)))
manifest['runtime_sources_note']='Inherited frozen upstream source provenance; only host generated libc shim and host sed patch replaced as recorded in source_substitution. No Switch object changes.'
manifest['transfer_reference']=dict(receipt=str(T),sha256=sha(T),manifest_sha256=transfer['preserved']['manifest'],configuration_sha256=transfer['preserved']['configuration'],image_sha256=base['image_sha256'],already_verified_bytes=transfer['total_verified_bytes'],repeat_transfer=False)
config=Path(transfer['physical_output'])/'config.json';assert sha(config)==transfer['preserved']['configuration'];shutil.copyfile(config,O/'physical-config-unchanged.json')
manifest['configuration_copy']=str(O/'physical-config-unchanged.json')
save(O/'manifest.json',manifest)
save(O/'receipt.json',dict(task='T969',status='ELF_READY_NOT_EXECUTED',binary=str(exe),binary_sha256=manifest['binary_sha256'],binary_bytes=exe.stat().st_size,manifest=str(O/'manifest.json'),manifest_sha256=sha(O/'manifest.json'),control_sha256=expected,patch_commit=fix['commit'],objects_verified=517,objects_replaced=1,objects_unchanged=516,corpus_count=466,FAST_HLE=1,unit_controls='T945 conformant controls reused; not rerun',c_free_before=before,c_free_after=shutil.disk_usage('/mnt/c').free,devices_accessed=False,game_execution=False,limitations=['No native game run or crash resolution claim','Original launcher143 cause remains unestablished'] ))
print('READY',manifest['binary_sha256'],exe.stat().st_size)
