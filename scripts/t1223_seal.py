"""Seal T1223 (LTO runtime y HLE) experimental payload and concrete ABI blocker."""
from pathlib import Path
import json,shutil,subprocess
from t1223_prepare import R,O,BD,T,sha,write

def main():
 x=json.loads((O/'inputs.json').read_text());normal=json.loads((O/'normal-receipt.json').read_text());lto=json.loads((O/'lto-receipt.json').read_text())
 assert normal['status']=='PASS_NORMALIZED' and len(normal['objects'])==50
 assert lto['status']=='PASS_LTO' and len(lto['objects'])==50
 for item in x['files'].values():assert sha(item['frozen'])==item['sha256']
 assembly={}
 for name in x['unchanged_assembly']:
  shutil.copy2(BD/name,O/'originals'/name);assembly[name]=sha(BD/name)
 for row in x['objects']:
  assert sha(BD/row['name'])==sha(O/'originals'/row['name'])==row['original_sha256']
  assert sha(row['source'])==row['source_sha256']
 for row in normal['objects']:assert sha(O/'normal'/row['name'])==row['output_sha256']
 for row in lto['objects']:assert sha(O/'lto'/row['name'])==row['output_sha256']
 strict=json.loads((O/'link-strict/receipt.json').read_text());assert strict['returncode']!=0
 log=(O/'link-strict/link.log').read_text();assert 'import_slots' in log and 'lto-type-mismatch' in log
 ref=O/'reference';ref.mkdir(exist_ok=False)
 for src,name in [('/mnt/v/masseffect/me1-sw2/out/profiler84-runtime-inputs/receipt.json','runtime84-receipt.json'),('/home/icasula/e1-t1008-object-wakes83/out/t1008/delivery.json','hle84-delivery.json'),('/home/icasula/e2-t1008-nro84/out/t1008/objects.json','objects84.json')]:shutil.copy2(src,ref/name)
 tools=json.loads((O/'tools.json').read_text())
 receipt=dict(task='T1223 (LTO runtime y HLE)',status='BLOCKED_IMPORT_SLOTS_TYPE_MISMATCH',reference_commit=x['reference_commit'],integration_base=x['integration_base'],reference_nro_sha256=x['reference_nro_sha256'],normal_objects=50,lto_objects=50,unchanged_assembly=assembly,only_compile_option_change=['-flto'],baseline='50/50 PASS_NORMALIZED: allocated sections, symbols, relocations, ABI metadata',tools=tools,blocker=dict(symbol='import_slots',producer='out/pd3-gen/imports_gen.c:4: uint32_t type; uint64_t vaddr;',consumer='runtime/switch/source/lift_dispatch.c:32: uint64_t vaddr; uint32_t type;',evidence='link-strict/link.log',strict_returncode=strict['returncode'],action='Resolve declaration incompatibility as a separate source/ABI change before promotion; do not suppress the diagnostic.'),link_scope='Relocatable link forces real LTO code generation; external references remain unresolved. No final ELF/NRO or check_nro performed.',e3_library=dict(path=None,status='Awaiting E3 library receipt; compatibility not claimed',required_compiler=tools['gcc'],required_plugin=tools['liblto_plugin.so'],required_linker=tools['ld']),reproduction='t1223_replay.py --inputs THIS_DIRECTORY --out NEW_DIRECTORY; all effective sources and headers included',replay_smoke='replay-guest-context/receipt.json',limitations=['No performance comparison or promotion','No profiler or new C++ conversions','No CPU candidate from E1 mixed in','No FTP','integration/me1 unchanged'])
 write(O/'receipt.json',receipt);print(receipt['status'],flush=True)
if __name__=='__main__':main()
