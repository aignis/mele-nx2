"""Verify replacement identity and summarize preserved corrected observer attempt."""
from pathlib import Path
import json,hashlib,gzip,datetime,csv,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2434';M=W/'metadata/tasks/T2434';M.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def win(p):return Path(p.replace('/mnt/v/','V:/'))
m=read(O/'manifest.json');old=read(R/'out/t2406/manifest.json');q=read(O/'bank-results.json');native=read(O/'native-gates.json')
assert len(m['changed'])==1 and len(m['retained_hook_objects'])==59 and len(q['runs'])==len(native['rows'])==42
loads={l[5:].strip() for l in (O/'thor-ring-stress.map').read_text().splitlines() if l.startswith('LOAD ')}
assert {r['object'] for r in m['rows']}|{m['witness']['object']} <= loads
assert m['changed'][0]['previous']['object'] not in loads and old['witness']['object'] not in loads
for row in m['rows']:
 for key in ['source','object','compile_receipt']:assert sha(win(row[key]))==row[key+'_sha256']
for row in m['retained_inputs']:assert sha(win(row['path']))==row['sha256']
for rp in [O/'receipts/code_174.o.json',O/'receipts/witness.json']:
 rec=read(rp);assert rec['compile_returncode']==0
 for src in rec['sources']:
  assert src['sha256_before']==src['sha256_after']
  if src['origin']=='git':assert src['sha256_before']==src['git_blob_sha256']
 for trans in rec['transformations']:
  assert trans['script']['sha256_before']==trans['script']['git_blob_sha256']
assert sha(win(m['baseline_elf']['path']))==m['baseline_elf']['sha256']
g=O/'game';attempt=read(g/'result.json');startup=read(g/'startup-proof.json')
with gzip.open(g/'device/startup.log.gz','rt',errors='replace') as f:ring=[l.rstrip() for l in f if l.startswith(('RING_WITNESS','RING_INVARIANT_FAIL'))]
assert any('active=1' in l for l in ring)
records=[json.loads(l) for l in (g/'snapshots.jsonl').read_text().splitlines()] if (g/'snapshots.jsonl').exists() else []
summary=read(g/'results.json')['summary'] if (g/'results.json').exists() else None
if summary:
 assert attempt['failure'] is None and not any(l.startswith('RING_INVARIANT_FAIL') for l in ring)
 assert all(r['ring_witness']['enabled']==1 for r in records)
 assert records[-1]['ring_witness']['calls']>records[0]['ring_witness']['calls']>0
 assert startup['originals_unchanged'] and startup['local_working_seed_unchanged']
prior=read(R/'out/t2417/summary.json');deltas={}
for ref in ['clean','off-measured']:
 b=prior['variants'][ref]['summary'];deltas[ref]=dict(submitflip_percent=100*(summary['submitflip_s']['mean']/b['submitflip_s']['mean']-1),cpu_ms_frame_percent={k:100*(summary['cpu_ms_frame'][k]['mean']/b['cpu_ms_frame'][k]['mean']-1) for k in summary['cpu_ms_frame']}) if summary else None
result=dict(task='T2434',status='EXPERIMENTAL_ON_STABLE' if summary else 'EXPERIMENTAL_ON_STOPPED',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='c28bbf1d',input_commit_T2406='fde3c203',measurement_T2417_commit='cf8d2f8b',excluded_only=dict(pc='0x8f6ad8',event=3),site_counts=m['counts'],new_object_receipts={n:sha(O/n) for n in ['receipts/code_174.o.json','receipts/witness.json']},retained_hook_objects=59,witness_object_identical=old['witness']['object_sha256']==m['witness']['object_sha256'],qemu_status=q['status'],qemu_runs=len(q['runs']),native_status=native['status'],native_runs=len(native['rows']),binary=m['binary'],restoration_probes=len(read(O/'probe-proof.json')),attempt=attempt,ring_lines=ring,ring_samples=[dict(label=r['label'],state=r['ring_witness']) for r in records],summary=summary,deltas=deltas,limits=['Experimental, outstanding corpus I/O corrections: no closure4.2/4.3 or F4 acceptance','Existing CROSS-only load reaches Normandy and stationary windows; no movement or additional streaming claim','Game wrap/reuse not separately counted; synthetic bank explicitly covers wrap/reuse and retained T2401 covers lift_sync handoff','Clean/OFF preserved from T2417; corrected ON excludes one initialization-only disabled hook relative to old OFF; sequential session, no randomized repetition','ON observer uses relaxed auxiliary atomics/syscalls and changes timing; no safety proof from absent failure','No NRO, SD or FTP','59 hook objects retain their original T2406 compile receipts; corpus/runtime provenance limits inherited, no global source-to-object PASS'],evidence={str(p.relative_to(O)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in O.rglob('*') if p.is_file() and p.suffix not in ['.elf','.s','.o','.pyc'] and p.name not in ['result.json','table.csv']})
(O/'result.json').write_text(json.dumps(result,indent=2));(M/'result.json').write_text(json.dumps(result,indent=2))
with (O/'table.csv').open('w',newline='') as f:
 c=csv.writer(f)
 for row in csv.reader((R/'out/t2417/table.csv').open()):c.writerow(row)
 c.writerow(['T2434 corrected ON',result['status'],summary['submitflip_s']['mean'] if summary else None,summary['submitflip_s']['sd'] if summary else None,*[summary['cpu_ms_frame'][g]['mean'] if summary else None for g in ['main','draw-submit','other']]])
print(result['status']);print(json.dumps(deltas,indent=2));print(ring)
