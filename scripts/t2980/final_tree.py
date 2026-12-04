"""Finalize the direct tree comparison and joint T2980 evidence."""
from pathlib import Path
import json,hashlib,csv,statistics,datetime,sys
O=Path('V:/masseffect/me1-sw2/out/t2980');P=O/'thor-tree-combined';rows=json.loads((P/'windows.json').read_text());assert len(rows)==16
E=json.loads((P/'evaluation.json').read_text());M=json.loads((O/'tree-manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with (O/'tree-pairs.csv').open('w',newline='')as f:
 w=csv.writer(f);w.writerow(['pair','f4_ns','cpp_ns','delta_percent'])
 for i in range(8):w.writerow([i+1,rows[2*i]['timing']['ns_per_traversal'],rows[2*i+1]['timing']['ns_per_traversal'],E['paired_percent'][i]])
r=dict(task='T2980',status='PASS_EIGHT_DIRECT_TREE_PAIRS',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tree_delivery_commit='363a7971a1c679952ed66a04ab7b805521b35c68',proof=dict(path=M['proof'],sha256=sha(Path(M['proof']))),native_parity=dict(path=M['native_parity'],sha256=sha(Path(M['native_parity']))),binaries={m:dict(path=M[m]['binary'],sha256=sha(Path(M[m]['binary'])))for m in ['instruction','block']},manifest_sha256=sha(O/'tree-manifest.json'),evaluation=E,paired_median_percent=statistics.median(E['paired_percent']),sessions=json.loads((O/'thor-tree-combined/sessions.json').read_text()),paths=['out/t2980/tree-pairs.csv','out/t2980/thor-tree-combined/windows.json','out/t2980/thor-tree-combined/evaluation.json','out/t2980/thor-tree-resume/adb.jsonl'],core=0,cpu_mask='1',limits=['Directed synthetic parent/child fixture of real F4 functions, not a physical tree capture.','1152 cases, 576 callbacks checked per execution; 256 repeats per case timed with diagnostics OFF.','Initial restoration and final comparison excluded; native register transport and flags extraction timed. No full-game, GPU, CP or physical Switch claim.','Eight pairs run after prefix session; no overlapping Thor measurements; DVFS observed not fixed.'])
(O/'tree-receipt.json').write_text(json.dumps(r,indent=2)+'\n');D=Path('metadata/tasks/T2980');
if '--out-only' not in sys.argv:
 (D/'tree-receipt.json').write_bytes((O/'tree-receipt.json').read_bytes());(D/'tree-pairs.csv').write_bytes((O/'tree-pairs.csv').read_bytes())
prefix=json.loads((O/'prefix-receipt.json').read_text());combined=dict(task='T2980',status='COMPLETE_TWO_DIRECT_EIGHT_PAIR_COMPARISONS',prefix_receipt='out/t2980/prefix-receipt.json',tree_receipt='out/t2980/tree-receipt.json',prefix=prefix['evaluation'],tree=E,scope='Two directed microbenchmarks only. Internal C++ pairs T2974 are separate and do not decide continuation under #850.')
(O/'receipt.json').write_text(json.dumps(combined,indent=2)+'\n');
if '--out-only' not in sys.argv:(D/'receipt.json').write_bytes((O/'receipt.json').read_bytes())
print(json.dumps(dict(modes=E['modes'],paired_median=r['paired_median_percent'],paired_mean=E['paired_mean_percent'],CI=E['paired_95CI_percent'])))
