"""Bind independent bank evidence and changed target objects for E2 composition."""
from pathlib import Path
import hashlib,json,subprocess,os
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2290-native-registry');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
bank=json.loads((O/'bank.json').read_text());target=json.loads((O/'switch.json').read_text());assert bank['source_blobs_match'] and bank['stale_queries']==0 and target['status']=='PASS_TARGETED_SWITCH_ON_OFF'
for name,h in bank['source_hashes'].items():assert sha(W/name)==h
for row in target['rows']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=json.loads(Path(row['receipt']).read_text());assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256']
text=(W/'runtime/switch/source/lift_native_registry.inc').read_text();assert 'svcGetThreadList' not in text
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
m=dict(task='T2290',status='DELTA_READY_BANK_PASS_NOT_FINAL_NRO',commit=commit,parent_integration='26218ba40cf23822e2dd721f3479d5c4b82c4401',bank=dict(path=str(O/'bank.json'),sha256=sha(O/'bank.json')),target=dict(path=str(O/'switch.json'),sha256=sha(O/'switch.json')),runtime_sources=['runtime/switch/source/lift_sync.c','runtime/switch/source/lift_native_registry.inc','runtime/switch/source/lift_runtime_trace.h','runtime/switch/source/lift_trace_capture.c'],changed_objects=[x for x in target['rows'] if x['mode']==1],archive=dict(path=str(O/'libt2290-native-registry-1.a'),sha256=sha(O/'libt2290-native-registry-1.a')),link_flags=target['required_link_flags'],tests=dict(activation='Production overlay A action, default OFF, real60s, Stop/seal, export and persisted readback',concurrency='8 real closes, one failed close retained then successfully closed, parallel create/snapshot, handle reuse generations, zero stale queries',capacity='260 real pthread creations/closes; explicit overflow after lifetime capacity256',sanitizers='ASan and UBSan',stream=str(bank['records'])+' records, no loss, analyzer COMPLETE'),limits=bank['limits']+target['limits'])
(O/'delivery-manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['status'])
