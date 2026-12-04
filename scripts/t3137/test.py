"""Frozen T3134 bank, exact T3135 cfg33/LF + manual/LF; actual T3125 producer."""
from pathlib import Path
import subprocess
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
s=subprocess.check_output(G+['show','40a861dbd9ac9a644fe471a9c077ece6d4db88cf:scripts/t3134/test.py'],text=True)
s=s.lstrip('\ufeff')
s=s.replace('t3134','t3137').replace('T3134','T3137')
a=s.index("spec=importlib.util.spec_from_file_location('pm4'")
s=s[:a]+r"""
import shutil
saved=O/('run-'+uuid.uuid4().hex);shutil.copytree(run_dir,saved)
# Preserve every output before checking; modes 5/6 deliberately have no PM4 .partial container.
files=list((saved/'sdmc:/switch').iterdir());names=[p.name for p in files]
assert (saved/'sdmc:/switch/me1-r0v3.cfg').read_bytes()==bytes.fromhex('330a')
assert (saved/'sdmc:/switch/me1-r0v3.scene').read_bytes()==b'manual\n'
seg=next(p for p in files if p.name.endswith('.segments.json'))
profile=next(p for p in files if p.name.endswith('.profile.json'))
cpu=next(p for p in files if p.name.endswith('.cpu.json'))
assert not any(p.name.endswith('.partial') for p in files)
pr=json.loads(profile.read_text());cp=json.loads(cpu.read_text());raw=json.loads(seg.read_text())
assert pr['metadata']['mode']==6 and pr['metadata']['completed_frame_marks']==3
assert {r['ticket'] for r in pr['ticket_counts']}=={110,111,112}
assert {r['frame'] for r in pr['ticket_counts']}=={0,1,2}
assert sum(r['packets'] for r in pr['ticket_counts'])==3
assert cp['outstanding_samples']==0 and cp['dropped_observation_records']==0 and cp['read_failures']==0
spec=importlib.util.spec_from_file_location('reader',reader);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
y=mod.run(saved);(O/'reader-result.json').write_text(json.dumps(y,indent=2));assert y['status']=='COMPLETE',y
assert len(y['captures'])==1
capture=y['captures'][0];assert {t['ticket'] for t in capture['tickets']}=={110,111,112};assert not capture['loss'] and not capture['issues']
rr=[r for r in raw['segments'] if r['kind']==0];assert len(rr)==6 and all(r['first_frame'] in (0,1,2) and r['last_frame'] in (0,1,2) for r in rr)
assert all(t['segments']==2 and t['complete'] for t in capture['tickets'])
subprocess.run(['python3',str(reader),str(saved),str(O/'preserved-reader-result.json')],check=True)
assert sha(C/'T3125-manual-ticket-cpu.nro')==EXPECTED
for f in [B/'trigger.cpp',B/'facade.c',B/'trigger']:shutil.copy2(f,O/('bank-'+f.name))
receipt=dict(task='T3137',status='PASS_QEMU_EXACT_T3135_CONFIG',nro_sha256=EXPECTED,producer=PRODUCER,cfg_hex='330a',scene_hex=b'manual\n'.hex(),selected_mode=6,premark_frames=9,postmark_frames=3,tickets=[110,111,112],resumed_segments=len(rr),reader_status=y['status'],loss=False,issues=[],binary_sha256=sha(B/'trigger'),preserved_run=str(saved),reader_commit=READER,reader_sha256=sha(reader),source_binding_sha256=sha(O/'source-binding.json'),files={str(p.relative_to(saved)):sha(p) for p in saved.rglob('*') if p.is_file()},evidence={n:sha(O/n) for n in ['trigger.log','reader-result.json','preserved-reader-result.json']},cpu_summary={k:cp[k] for k in ['read_calls','read_failures','outstanding_samples','dropped_observation_records','frequency_hz']},first_expected_difference='cfg33 selects totals+sample mode6: profile/cpu/segments, no PM4 .partial/admission scene; persistent status TOTALES detenidos',limits=['Same simulation as T3134: synthetic menus/scene/graphics and controlled presentation; actual overlay facade/queue/allocator/CP hooks/capture/profile/reader','AArch64 Linux QEMU CLOCK_THREAD_CPUTIME_ID, not Horizon SVC permissions, GPU or physical timing','manual+LF is an arm gate, not evidence that Normandy loaded','CPU packet sampler remains production Bernoulli 1/64; an empty sample set does not establish zero packet CPU; segments cover all resumed intervals'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS T3137',EXPECTED,'mode6 segments/profile/cpu COMPLETE',flush=True)
"""
exec(compile(s,'frozen-t3134-mode6','exec'))
