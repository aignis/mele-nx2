#!/usr/bin/env python3
"""T1454 (registro permanente): compose delivered objects over exact 122, no compilation."""
from pathlib import Path
import hashlib,json,subprocess,shutil,os,struct
R=Path(__file__).resolve().parents[2]; O=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed'); B=O.parent/'122-memory-recovery-nosve'; E=O.parent/'124-terminal-runtime'
TARGET='124-terminal-record-ME1'; SW=R/'runtime/switch'; BUILD=SW/('build-'+TARGET)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
 return h.hexdigest()
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,v): Path(p).write_text(json.dumps(v,indent=2)+'\n')
i=read(B/'identity-effective.json'); e=read(E/'receipt.json'); prep=read(O/'preparation.json')
F=O.parent/'124-terminal-runtime-fixed'; fixed=read(F/'receipt.json')
assert fixed['commit']=='864bb35569e6d7685443cd3bf60e203b94e172ba'
assert fixed['base_commit']==e['commit'] and fixed['old_object_sha256']==e['extra_objects']['lift_terminal_record.o']
for line in (F/'SHA256SUMS').read_text().splitlines():
 expected,n=line.split('  ',1); assert sha(F/n)==expected,n
assert sha(F/'objects/lift_terminal_record.o')==fixed['new_object_sha256']
assert sha(F/'objects/lift_terminal_exit.o')==e['extra_objects']['lift_terminal_exit.o']
assert e['commit']=='aaddfa0ab3eeae6b964a4dc83f46be6913bb433a'
assert e['base_commit']==prep['base_commit']=='474b5ca6d3203dd9edf70b730bdb56584e59720d'
for line in (E/'SHA256SUMS').read_text().splitlines():
 expected,n=line.split('  ',1); assert sha(E/n)==expected,n
assert sha(E/'terminal_record.h')==prep['terminal_contract_sha256']
for original in (E/'source').iterdir():
 src=(F/'source'/original.name) if (F/'source'/original.name).exists() else original
 assert src.read_bytes()==(SW/'source'/src.name).read_bytes(),src.name
for src in (F/'source').iterdir(): assert src.read_bytes()==(SW/'source'/src.name).read_bytes(),src.name
# The expanded shared contract adds capacities only; GPU ABI declarations stay identical.
import re
def declarations(path): return re.sub(r'\s+','',re.sub(r'^#define LIFT_TERMINAL_[A-Z_]+ +[0-9]+$', '', re.sub(r'/\*.*?\*/','',Path(path).read_text(),flags=re.S),flags=re.M)).split('voidlift_terminal_record',1)[1]
assert declarations(E/'terminal_record.h')==declarations(F/'terminal_record.h')

for p,h in prep['protected_archives'].items(): assert sha(p)==h,p
assert sha(prep['gpu_archive'])==prep['gpu_archive_sha256']
assert e['gpu_archive_sha256']==read(O.parent/'124-terminal-gpu-fixed/receipt.json')['blocked_archive_sha256']
assert sha(O/'test-preset.json')==sha(B/'test-preset.json')
BUILD.mkdir(exist_ok=True)
assert not (SW/(TARGET+'.elf')).exists(),'Clean link required: existing ELF'
assert not (SW/(TARGET+'.nro')).exists(),'Clean link required: existing NRO'
for name,h in i['runtime'].items():
 src=Path('/home/icasula/e2-t1422-compose122/runtime/switch/build-122-memory-recovery-ME1')/name
 assert sha(src)==h
 shutil.copy2(src,BUILD/name)
for name,v in e['replace_objects'].items():
 assert i['runtime'][name]==v['base_sha256'] and sha(E/'objects'/name)==v['new_sha256']
 shutil.copy2(E/'objects'/name,BUILD/name)
e['extra_objects']['lift_terminal_record.o']=fixed['new_object_sha256']
for name,h in e['extra_objects'].items():
 src=(F/'objects'/name) if (F/'objects'/name).exists() else E/'objects'/name
 assert sha(src)==h; shutil.copy2(src,BUILD/name)
for name,h in e['unmodified_runtime'].items(): assert sha(BUILD/name)==h
objects={p.name:sha(p) for p in BUILD.glob('*.o')}; assert len(objects)==63
shutil.copytree(E,O/'candidate-inputs/runtime',dirs_exist_ok=True)
shutil.copytree(F,O/'candidate-inputs/runtime-fixed',dirs_exist_ok=True)
shutil.copy2(F/'terminal_record.h',O/'candidate-inputs/terminal_record-final.h')
shutil.copy2('/home/icasula/e2-t1422-compose122/runtime/switch/122-memory-recovery-ME1.nacp',SW/(TARGET+'.nacp'))
link=read(B/'link-command.json'); cmd=link['command']; cmd=[x.replace('122-memory-recovery-ME1',TARGET) for x in cmd if x!='dist']
cmd[1]='MAKE=make '+' '.join('-o '+n for n in sorted(objects))
cmd=[('VIDEOCORE_LIB='+prep['gpu_archive']) if x.startswith('VIDEOCORE_LIB=') else x for x in cmd]
env=os.environ.copy(); env.update(link['env']); link=dict(command=cmd,env=link['env'],cwd=str(SW)); dump(O/'link-command.json',link)
with (O/'run-link.log').open('w') as f: subprocess.run(cmd,cwd=SW,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
for name,h in objects.items(): assert sha(BUILD/name)==h,'Object changed during link: '+name
for src in [SW/(TARGET+'.nro'),BUILD/(TARGET+'-nx2.elf'),BUILD/(TARGET+'.map')]: shutil.copy2(src,O/src.name)
elf=O/(TARGET+'-nx2.elf'); nro=O/(TARGET+'.nro')
with (O/'check_nro.log').open('w') as f: subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(nro),str(elf)],stdout=f,stderr=subprocess.STDOUT,check=True)
# Reconvert patched ELF without any patch or build, using exact candidate NACP.
conv=O/'binary'; conv.mkdir(exist_ok=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(conv/'converted.nro'),'--nacp='+str(SW/(TARGET+'.nacp'))],check=True)
assert sha(conv/'converted.nro')==sha(nro)
build=nro.read_bytes()[0x40:0x50].hex()
dump(O/'runtime-delta.json',dict(replaced=e['replace_objects'],added=e['extra_objects'],unchanged=e['unmodified_runtime'],effective_objects=objects))
dump(O/'identity-effective.json',dict(task='T1454 (registro permanente)',status='LINK CHECK_NRO BINDING PASS; FINAL CALL PROOF/QEMU/REVIEW/ISA PENDING',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e2/t1454-compose124',base_commit=e['base_commit'],base_nro_sha256=e['base_nro_sha256'],runtime_commit=e['commit'],runtime_fix_commit=fixed['commit'],terminal_contract_sha256=sha(F/'terminal_record.h'),runtime_capacity=fixed['capacities'],gpu_commit=prep['gpu_commit'],build_id=build,NRO=dict(name=nro.name,bytes=nro.stat().st_size,sha256=sha(nro)),ELF=dict(name=elf.name,bytes=elf.stat().st_size,sha256=sha(elf)),runtime=objects,effective_archives={**prep['protected_archives'],prep['gpu_archive']:prep['gpu_archive_sha256']},superseded_gpu_archive=next(p for p in prep['protected_archives'] if p.endswith('/libshadps4_videocore_sw2.a')),corpus=i['corpus'],configs=i['configs'],private_libgcc_sha256=i['private_libgcc_sha256'],private_unwind_sha256=i['private_unwind_sha256'],test_preset_sha256=sha(O/'test-preset.json'),binary_binding='whole ELF-to-NRO conversion identical',recompiled_objects=0,unit_tests_repeated=False,review='PENDING',ISA='PENDING',physical=False,FTP=False))
print('LINK CHECK_NRO BINDING PASS',TARGET,'build',build,'NRO',sha(nro),flush=True)
