from pathlib import Path
import json,subprocess,hashlib,shutil,sys,re
R=Path('/home/icasula/e2-t1510-normandy');O=Path(__file__).resolve().parent;B=O.parent/'126-jumptable-savedata-prepared'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
i=json.loads((B/'identity-effective.json').read_text());before={}
for line in (B/'SHA256SUMS').read_text().splitlines():
 expected,n=line.split(None,1);assert sha(B/n)==expected,n;before[n]=expected
assert i['NRO']['sha256']=='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
source=O/'source';source.mkdir(exist_ok=True)
for n in ['lift_threads.c','lift_dispatch.c','lift_overlay.c','lift_perf.c','lift_hle_observer_impl.h']:shutil.copy2(R/'runtime/switch/source'/n,source/n)
shutil.copytree(R/'runtime/switch/profiler',O/'profiler',dirs_exist_ok=True)
shutil.copytree(R/'out/t1300',O/'profiler-evidence',dirs_exist_ok=True,ignore=shutil.ignore_patterns('bench','adapter','registry','adapter-off','concurrent-*','abi-gate','integrated-bench-*','bridge-gate','window-gate'))
verify=json.loads((R/'out/t1300/verification.json').read_text());assert verify['status']=='PASS'
sys.path.insert(0,str(R/'tests/t1300'));from dictionary import dictionary
dictionary126=dictionary(B/i['ELF']['name']);assert dictionary126['elf_sha256']==i['ELF']['sha256']
text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',str(B/i['ELF']['name'])],text=True)
dictionary126['guest_functions']=[dict(guest=hex(int(m[1],16)),name='_fn_0x'+m[1],host=parts[0]) for line in text.splitlines() if len(parts:=line.split())==3 and (m:=re.fullmatch(r'_fn_0x([0-9a-f]+)',parts[2]))]
dictionary126['reference_nro']=i['NRO'];dictionary126['corpus_objects']=i['corpus'];(O/'dictionary126.json').write_text(json.dumps(dictionary126,indent=2))
off=O/'off';off.mkdir(exist_ok=True);build=Path('/home/icasula/e2-t1497-compose126/runtime/switch/build-126-jumptable-savedata-ME1')
for n in ('lift_threads.o','lift_dispatch.o','lift_overlay.o','lift_perf.o'):
 assert sha(build/n)==i['runtime'][n];shutil.copy2(build/n,off/n)
lib=next(Path(p) for p in i['effective_archives'] if p.endswith('off/libguest_profiler_switch.a'));assert sha(lib)==i['effective_archives'][str(lib)];shutil.copy2(lib,off/'libguest_profiler_switch.a')
assert 'lift_terminal_indirect("indirect_unmapped"' in (source/'lift_dispatch.c').read_text()
assert 'pf_switch_principal();' in (R/'runtime/switch/source/runtime_lift.c').read_text()
assert '&lift_host_active_context_v2' in (O/'profiler/switch_capture.c').read_text()
assert 'pc_mark(&capture,mark_ns)' in (O/'profiler/switch_capture.c').read_text()
assert all(sha(B/n)==expected for n,expected in before.items())
report=dict(status='PASS',profiler=verify,energy_host=True,energy_arm64=True,ui_host=True,ui_arm64=True,manual_only=True,duration_seconds=45,energy_choices=['Normal','Alto','Carga'],boot='Normal',energy_changes_during_RUN='blocked, including reset defaults',scene='Normandy (operator-selected, not auto-detected)',window='one manual accepted mark per boot; subsequent marks rejected by existing one-shot adapter',dictionary_guest_functions=len(dictionary126['guest_functions']),base_manifest_files_preserved=len(before),physical_validation=False,limitations=['No final NRO link or console test','No per-HLE CPU milliseconds; existing logical stacks and 100 Hz sampling','Single capture window per boot, configuration immutable after guest starts','Discard first PF_FRAME interval after mark; use binary actual_start_ns/end_ns for correlation'])
(O/'verification.json').write_text(json.dumps(report,indent=2));print('PACKAGE PASS',report['dictionary_guest_functions'],'functions;',len(before),'base files preserved')
