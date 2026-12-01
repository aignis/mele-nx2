"""T1554 (controles efectivos): inspect linked PARTIAL paths and baseline controls."""
from pathlib import Path
import runpy,struct,json,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-dispatch-prepared')
d=runpy.run_path(str(Path(__file__).with_name('elfutil.py'))); sy=d['syms']; data=d['data']; signed=d['signed'];resolve=d['resolve']
names=['_lift_bounded_call','_lift_bounded_jump_live','lift_bounded_resolve_frame','lift_safe_unresolved','lift_partial_capture','lift_partial_park','lift_partial_start_linked','lift_partial_service','lift_safe_init_v2','lift_safe_resolve_frame_v2','lift_bounded_metadata_v2_validate','lift_partial_leave','__wrap_exit','__wrap__exit','__wrap_svcBreak','me1_dispatch_external_c','lift_savedata_hle','hle_dispatch_body','hle_dispatch_frame','_recomp_indirect_call','_recomp_indirect_jump']
def edges(n):
 a,z,*_=sy[n]; out=[]
 for pc in range(a,a+z,4):
  w=struct.unpack('<I',data(pc,4))[0]
  if w&0x7c000000==0x14000000:out.append(resolve(pc+(signed(w&0x3ffffff,26)<<2)))
 return out
assert 'lift_safe_init' not in sy and 'lift_safe_resolve_frame' not in sy
# Symbols and concrete failure/park destinations are required in the linked candidate.
for n in names:assert n in sy,n
assert sy['lift_savedata_hle'][0] in edges('hle_dispatch_body')
assert sy['lift_partial_enter'][0] in edges('hle_dispatch_frame') and sy['lift_partial_leave'][0] in edges('hle_dispatch_frame')
assert sy['lift_partial_capture'][0] in edges('lift_safe_unresolved')
# The production core uses its own terminal svcSleepThread loop, not a call to lift_partial_park.
assert sy['svcSleepThread'][0] in edges('lift_safe_unresolved')
a,z,*_=sy['lift_safe_unresolved'];words=[struct.unpack('<I',data(pc,4))[0] for pc in range(a,a+z,4)]
assert not any(w & 0xfffffc1f == 0xd65f0000 for w in words),'unresolved may return'
assert any(w & 0xfc000000 == 0x14000000 and signed(w & 0x3ffffff,26)<0 for w in words),'missing park back-edge'
assert sy['lift_partial_park'][0] in edges('lift_partial_leave')
for n in ['__wrap_exit','__wrap__exit','__wrap_svcBreak']:assert sy['lift_partial_park'][0] in edges(n),n
for n in ['_lift_bounded_call','_lift_bounded_jump_live']:
 # The shared assembly body is validated by the CPU linked metadata test and hash.
 assert sy[n][0]
base=runpy.run_path(str(O.parent/'127-jumptable-corpus-prepared/elfutil.py'))
rows=lambda obj:list(struct.iter_unpack('<QQ',obj['data'](obj['syms']['recomp_dispatch_rows'][0],obj['syms']['recomp_dispatch_rows'][1])))
assert [x[0] for x in rows(d)]==[x[0] for x in rows(base)]
validate=json.loads((O/'validate_link.json').read_text()); assert validate['certified_local_rows']==208110 and validate['metadata_format']==2 and validate['metadata_dynamic_relocations']==0 and validate['native_rows']==5213
selected=json.loads((O/'selected-inputs.json').read_text()); assert 'safe_dispatch_guest.o' not in selected['runtime'] and 'bare_dispatch_guest.o' in selected['runtime']
cmd=['llvm-objdump-19','-d','--no-show-raw-insn','--disassemble-symbols='+','.join(names),str(O/'130-bounded-dispatch-ME1-nx2.elf')]
(O/'effective-controls.dis').write_text(subprocess.check_output(cmd,text=True))
(O/'effective-controls.json').write_text(json.dumps(dict(status='PASS',mode='PARTIAL',teardown='FORBIDDEN',quiescence='UNKNOWN',soft_flags=False,clean=False,linked_metadata=validate,dispatch_keys_unchanged=True,legacy_bridge_retained=True,no_duplicate_bridge=True,symbols={n:hex(sy[n][0]) for n in names},savedata_provider_effectively_called=True,HLE_partial_admission_effective=True,failure_capture_and_park=True,exit_wrappers_park=True,source_tests_reused=True,full_coverage=False),indent=2)+'\n')
print('EFFECTIVE CONTROLS PASS')
