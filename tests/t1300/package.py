from pathlib import Path
import json,hashlib,shutil,subprocess
R=Path(__file__).resolve().parents[2];T=R/'tests/t1300';O=R/'out/t1300';D=Path('/mnt/v/masseffect/me1-sw2/out/t1300');D.mkdir(parents=True,exist_ok=True)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert json.loads((O/'verification.json').read_text())['status']=='PASS'
assert not subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True).strip(),'commit before packaging'
C=Path('/home/icasula/e2-t1283-compose110/runtime/switch/build-110-profiler-transfer-ME1')
ref=Path('/mnt/v/masseffect/me1-sw2/out/t1283-compose110/110-profiler-transfer-ME1.nro')
assert h(ref)=='faee9de15d8ab5c1b73b2193cf18b2bcfc121683fdcbc9a5a7268c3d0a45fcd8'
delta={n:dict(reference_sha256=h(C/n),candidate_sha256=h(O/n)) for n in ['lift_threads.o','lift_dispatch.o','lift_overlay.o']}
archive=Path('/home/icasula/e1-t1281-transfer/out/t1281/libguest_profiler_switch.a')
recipe=dict(task='T1300 (profiler HLE marcado)',target='113',commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e1/t1300-profiler113',producer=str(R),reference_nro=str(ref),reference_nro_sha256=h(ref),integration='integration/me1',object_delta=delta,profiler_archive=dict(reference_sha256=h(archive),candidate_sha256=h(O/'libguest_profiler_switch.a'),replace='libguest_profiler_switch.a',bridge_machine_code_unchanged=True),configuration=dict(schema=3,metadata_bytes=160,record_bytes=136,manual_mark=True,window_seconds=45,hz=100,depth=512,capacity=8192),memory=json.loads((O/'memory-by-object.json').read_text()),validation=json.loads((O/'verification.json').read_text()),overhead=json.loads((O/'overhead-integrated.json').read_text()),instructions=[
'Compose exclusively from integration/me1 using the exact effective 110 payload. Verify every reference hash before replacing only lift_threads.o, lift_dispatch.o, lift_overlay.o and the complete profiler archive. Keep runtime_lift.o, guest_context, instrumented corpus, GPU/backend and all other inputs from 110.',
'Use switch-commands.json to rebuild objects. lift_threads.c and effective110/lift_overlay.c,h are effective 110 overlays; preserve the frozen 110 UI and do not compile the newer tracked overlay. lift_threads.c is the effective 110 overlay with wait publications, not the newer tracked runtime source. LIFT_HLE_OBSERVER=1 must be enabled in both lift_dispatch and lift_threads. The observer copies owner state into the currently activated PF fiber under its lock; samples do not join two independently read records.',
'New v3 PcMeta/PfSample sizes require replacing the entire archive, never mixing capture/core/adapter members from v2. bridge.S machine code is verified identical. Existing hooks and LiftHleCall ABI preserved. Automatic delay is replaced by manual marking, even if historical compile flags still contain PF_DELAY_SECONDS=210.',
'Clean link, check_nro, effective payload receipt and final NRO/ELF/map build identity. Generate dictionary113.json using tests/dictionary.py FINAL113.elf --out dictionary113.json; dictionary110.json is a reference only. Site is full guest u64; raw runtime shim is opaque without load-base evidence.',
'Use tests/decoder.py for both v2 110 and v3 113. Header start_ns=0 while armed; footer start_ns is accepted mark timestamp, actual_start_ns first effective sampler tick. marker and mark_rejected are final metadata. Prebind or duplicate marks are rejected; one window per process.',
'Marcar tramo remains the UI action. State prefix ARMED/RUN/DONE/PART/FAIL is first in that menu row, with a compact PF status line in the monitor. Status-prefix pixel budget tested down to 320 pixels at scale 2; no additional rows/menu navigation.',
'Known HLE and known wait are logical sampled occupancy. Unknown/busy/unrooted remain explicit; no CPU-per-import or call-frequency inference. correlate.py consumes normalized cumulative snapshots and only whole intervals inside the marked window; does not consume historical display deltas as cumulative counts. Overlaps stay separate.',
'One independent review of the complete 113 NRO after composition. No physical test or FTP until the gates and review are complete. E1 coverage is host/QEMU and Switch object compilation; Horizon validation remains pending.'
],pending=['E2 clean composition of NRO 113','single independent complete-NRO review','Horizon physical validation after review'])
(O/'e2-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
for p in O.rglob('*'):
 if p.is_file() and (p.suffix in ['.json','.log','.o','.a','.inc'] or p.name=='wire.bin'):
  dest=D/p.relative_to(O);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
for src,dest in [(T,D/'tests'),(R/'runtime/switch/profiler',D/'source/profiler')]:shutil.copytree(src,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
for n in ['lift_dispatch.c','lift_hle_observer.h','lift_hle_observer_impl.h']:
 dest=D/'source/runtime'/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'runtime/switch/source'/n,dest)
files={str(p.relative_to(D)):h(p) for p in D.rglob('*') if p.is_file() and p.name!='receipt.json'}
(D/'receipt.json').write_text(json.dumps(dict(commit=recipe['commit'],files=files),indent=2)+'\n')
assert all(h(D/n)==sha for n,sha in files.items());print('PASS packaged and verified',len(files),'files')
