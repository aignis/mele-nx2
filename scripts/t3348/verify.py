import subprocess,json,hashlib
from pathlib import Path
O=Path('/mnt/v/masseffect/me1-sw2/out/t3348');bin='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
texts={}
for name in ['backend.cpp.o','lift_overlay.o']:
 for op,args in [('symbols',['nm','-C']),('relocations',['readelf','-Wr'])]:
  t=subprocess.check_output([bin+args[0]]+args[1:]+[str(O/name)],text=True);(O/(name+'.'+op+'.txt')).write_text(t);texts[name,op]=t
assert any(' W lift_runtime_renderer_settings_snapshot' in x or ' T lift_runtime_renderer_settings_snapshot' in x for x in texts['lift_overlay.o','symbols'].splitlines())
assert ' T lift_vc_renderer_settings_snapshot' in texts['backend.cpp.o','symbols']
for sym in ['lift_runtime_renderer_settings_snapshot','lift_vc_renderer_settings_snapshot']:
 assert any('CALL26' in x and sym in x for x in texts['backend.cpp.o','relocations'].splitlines()),sym
objects=json.loads((O/'objects.json').read_text());objects.update(status='PASS_OBJECTS_AND_CONTROLLED_BANK_NOT_FINAL_ELF',bank_sha256=hashlib.sha256((O/'bank.jsonl').read_bytes()).hexdigest(),limits=['phase sampled when renderer observes phase, not scheduler event','diagnostic runtime mask unknown; renderer diag snapshot supplies options','no final link or console execution'])
(O/'receipt.json').write_text(json.dumps(objects,indent=2)+'\n');print('PASS provider definition, renderer consumer and CALL26 edges; receipts retained')
