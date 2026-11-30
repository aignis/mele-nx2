from pathlib import Path
import subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/125-runtime-diagnostic')
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
for folder in ['source','objects','tests','evidence']:(O/folder).mkdir(exist_ok=True)
for name in ['lift_terminal_record.c','lift_terminal_runtime.h','lift_dispatch.c']:shutil.copy(R/'runtime/switch/source'/name,O/'source'/name)
for p in (R/'tests/t1472').glob('*'):
 if p.is_file():shutil.copy(p,O/'tests'/p.name)
for p in (R/'out/t1472/native').glob('*'):
 if p.is_file():shutil.copy(p,O/('objects' if p.suffix=='.o' else 'evidence')/p.name)
for name in ['result.json']:shutil.copy(R/'out/t1472'/name,O/'evidence'/('lifecycle-'+name))
shutil.copy(R/'out/t1452/result.json',O/'evidence/full-capture-result.json')
for plat in ['host','qemu','sanitized']:
 d=O/'evidence'/plat;d.mkdir(exist_ok=True)
 for p in (R/'out/t1472'/plat).glob('*'):
  if p.suffix in ['.log','.stderr']:shutil.copy(p,d/p.name)
(O/'delta.patch').write_bytes(subprocess.check_output(['git','-C',str(R),'diff','864bb3556',commit,'--','runtime/switch/source']))
receipt=dict(task='T1472 (salto indirecto y registro)',commit=commit,branch='e1/t1472-runtime-diagnostic',worktree=str(R),base_commit='864bb35569e6d7685443cd3bf60e203b94e172ba',effective_base='aff93cbbe1ad800d0d1017bb37314575d52bd1cd',base_nro_sha256='4a569804b49428dfda33e76ac2d5bf69aa907a9d3d9e25d9561866af1ee2c73d',base_elf_sha256='fc47b8fbe06df74f73ce63ebda7166a3531ec608192a65c58f16145700fdec26',corpus_changed=False,changed_objects=['lift_dispatch.o','lift_terminal_record.o'],unchanged_exit_object=True,tests='15 host/QEMU/sanitized lifecycle+dispatch and 24 full-field capture cases; SDK mocked on Linux; native Switch objects compiled, no NRO or physical run')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
(O/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(O).as_posix()}\n' for p in sorted(O.rglob('*')) if p.is_file() and p.name!='SHA256SUMS'))
print('packaged',commit)
