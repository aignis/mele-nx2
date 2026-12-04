"""Reuse immutable T3264 OFF control; never compose or alter a candidate."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3374';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads((R/p).read_text())
def evidence(p):return dict(path=p,sha256=sha(R/p))
d=read('out/t3264/delivery.json');rows=[]
for row in d['files']:
 p=Path(row['path']);assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes'];rows.append(row)
s=read('out/t3264/link-selection.json');base=read('out/t2643/identity.json')['selected']['switch'];selected=s['selected']['switch'];loads={l[5:].strip() for l in (R/'out/t3264/switch.map').read_text().splitlines()if l.startswith('LOAD ')}
assert set(selected)<=loads
for p,h in selected.items():assert sha(p)==h,p
# Exact F4 guest corpus and both T2592 mathematical objects retained.
corpus={p:h for p,h in base.items()if '/t2354-f41/' in p or '/t2643/' in p}
assert len(corpus)>100
for p,h in corpus.items():assert selected.get(p)==h,p
bank=read('out/t3264/bank/result.json');cases=[]
for rec in bank['off_readers']:
 run=Path(rec['run']);directory=next(p for p in run.parents if (p/'bank.log').exists());log=(directory/'bank.log').read_text();assert 'LAUNCHER_CALLBACK' in log
 if not directory.name.endswith('-fail'):
  events=[json.loads(l)for l in (run/'off-autobench.jsonl').read_text().splitlines()];mark=next(e for e in events if e['event']=='MARK');done=next(e for e in events if e['event']=='DONE');assert mark['duration_ms']==done['elapsed_ms']==100000
 assert rec['eligible'];cases.append(dict(case=directory.name,timer_ms=None if directory.name.endswith('-fail') else 100000,launcher=True,log_sha256=sha(directory/'bank.log')))
isa=read('out/t3265/verdict.json');assert isa['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA';assert isa['nro_sha256']==rows[-1]['sha256']
cmd=['python3',str(W/'scripts/check_nro.py'),str(R/'out/t3264/T3264-OFF-ME1.nro'),str(R/'out/t3264/switch-nx2.elf')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'check_nro.log').write_text(p.stdout+p.stderr);assert p.returncode==0
p=subprocess.run(['python3',str(W/'tools/sw2_ftp'),'self-test'],capture_output=True,text=True);(O/'ftp-self-test.log').write_text(p.stdout+p.stderr);assert p.returncode==0
prior=read('out/t3268/upload-receipt.json');assert prior['complete'] and all(prior['off_absent'].values())
refs=['out/t3264/delivery.json','out/t3264/link-selection.json','out/t3264/bank/result.json','out/t3265/verdict.json','out/t3268/receipt.json','out/t3268/upload-receipt.json','out/t3268/GUIA-T3264.txt']
result=dict(task='T3374',status='PASS_REUSE_LOCAL_GATES',canonical_nro=rows[-1],files=rows,rebuilt=False,copied=False,source_commit=d['source_commit'],baseline=dict(name='F4-V1+T2592',retained_guest_and_math_objects=len(corpus),exact=True),qemu=dict(reused=True,cases=cases,scope=d['full_session'],not_nro_boot=True),check_nro='PASS',isa=dict(reused=True,status=isa['status'],new_inputs=0),configuration=dict(local_or_remote_mutations=0,restoration='No-op: preparation changes no configuration. Prior OFF upload verified eight opt-ins absent.',live_off_preflight_required=True,live_restore_not_performed=True,procedure='E4 must retain exact prior bytes/absence and settings, restore after joint capture before OFF; use tools/sw2_ftp and require_off gate. Do not infer current SD state from historical receipt.',same_save_camera_clocks_required=True),provenance=d['provenance'],evidence=[evidence(p)for p in refs],t3350_untouched=True,disk_free={p:__import__('shutil').disk_usage(p).free for p in ['/mnt/c','/mnt/v']})
(O/'delivery.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS reuse',rows[-1]['sha256'],'corpus/math',len(corpus),'QEMU cases',len(cases),'no config mutation; live OFF preflight required')


