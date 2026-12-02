"""Consolidate prior validated runs plus pending combinations, without another QEMU run."""
from pathlib import Path
import hashlib,json,sys,re,shutil
R=Path(sys.argv[1]);W=Path(sys.argv[2]);O=R/'out/t2078-switch-bank';B=R/'out/t2075-edge-diagnosis';M=W/'metadata/tasks/T2078';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
idx=R/'out/t2033-f1/link-index.json';index=json.loads(idx.read_text());repl={x['previous']:x['selected'] for x in index['replacements']};effective=[repl.get(p,p) for p in index['inputs']]
old=json.loads((B/'input-hashes.json').read_text());pending=json.loads((O/'pending-results.json').read_text());archive=json.loads((O/'candidate-newlib-check.json').read_text());assert all(x['equal'] for x in archive.values()) and len(archive)==6
assert all(sha(p.replace('/mnt/v/','V:/'))==s for p,s in old['objects'].items() if not p.startswith('/tmp/'))
entries=[]
for path,digest in old['objects'].items():
 if path.startswith('/tmp/'):
  pp=O/'newlib'/Path(path).name;assert sha(pp)==digest;kind='candidate_pic_libg_member'
 else:
  assert path in effective;pp=Path(path.replace('/mnt/v/','V:/'));kind='candidate_selected_runtime_object'
 entries.append(dict(path=str(pp),sha256=digest,role=kind))
assert len(entries)==16
candidate=R/'out/t2033-f1/F1-runtime-ME1.nro';cr=json.loads((R/'out/t2033-f1/receipt.json').read_text());expected=cr['artifacts'][candidate.name]['sha256'];assert sha(candidate)==expected
matrix=[]
routes=[('memcmp','-1; additional positive60 ABI probe'),('strlen','4; valid edge1 and final empty0'),('wcslen','1'),('realloc','96-byte allocation retains initial32 bytes=0x35'),('calloc','4x8 zeroed bytes; overflow returns0'),('scePthreadGetthreadid','0x107 for fixture slot7'),('sceKernelGetProcessTimeCounter','positive counter, not timing calibration')]
for policy in ['defaults','master-zero','tier2-zero']:
 core=B/(policy+'.log');assert 'fixture core PASS' in core.read_text()
 for route,effect in routes:
  matrix.append(dict(route=route,policy=policy,status='PASS_DIRECTED',expected=effect,log=str(core.relative_to(R)),log_sha256=sha(core),ABI='x8-x15,NZCV,guest SP,d0 checked by shared entry wrapper; memcmp positive60 closes result=-1/error alias',extra_memcmp_log='out/t2078-switch-bank/abi-'+policy+'.log'))
for x in pending['results']:assert x['returncode']==0
for n in ['valid-fast','valid-fallback','invalid-direct']:assert 'PASS' in (B/(n+'.log')).read_text()
logs=[B/(n+'.log') for n in ['defaults','master-zero','tier2-zero','valid-fast','valid-fallback','invalid-direct','invalid-integrated','invalid-fallback']]+[O/(x['case']+'.log') for x in pending['results']]
for p in logs:shutil.copyfile(p,M/p.name)
files=[B/n for n in ['bank','bank.map','bank-switch.c','platform.c','registers.S','tp.S','run_bank.py','input-hashes.json','fault-disassembly.txt','receipt.json']]+[O/n for n in ['abi-bank','abi.map','abi_memcmp.c','effective.rsp','pending-results.json','candidate-newlib-check.json']]
r=dict(task='T2078',status='PASS_DIRECTED_CONTRACTS_ADAPTED_PLATFORM',candidate=dict(path=str(candidate.relative_to(R)),sha256=expected,source_commit=index['base'],link_index_sha256=sha(idx),map_sha256=sha(R/'out/t2033-f1/F1-runtime-ME1.map')),inputs=entries,archive='SDK PIC libg.a members byte-identical to retained six objects; candidate map cites this archive',matrix=matrix,strlen_matrix=dict(default_fast='valid-fast.log reused',forced_fallback='valid-fallback.log reused',master_zero='edge-master-zero.log new',tier2_zero='edge-tier2-zero.log new',invalid='direct UINT64_MAX; integrated SIGSEGV diagnostic only, never valid-input regression'),reused_QEMU_runs=8,new_QEMU_runs=5,production_objects_compiled=0,production_changed=False,bindings={str(p.relative_to(R)):sha(p) for p in files+logs},limits=['Not Horizon equivalence. Mutex/condition adapters use POSIX keyed objects; no Horizon scheduler or SVC fidelity claim.','svcGetThreadId ABI writes POSIX TID and returns Result0; guest threadid result is fixture slot7, not native console identity.','CNT register SIGILL adapter reads EL0 virtual counter; only positive result checked, not frequency or timing calibration.','Audio families/recorders, overlay and unexpected platform operations reject; no audio/renderer coverage.','ABI covers x8-x15,NZCV,guest SP,d0; v1-v7 seeded but not asserted, other vector/FP state not exhaustively covered.','Heap assertions cover zeroing, overflow and preserved bytes; no global heap/concurrency or GPU invalidation equivalence claim.','Unterminated strings have no supported integrated strlen return; diagnostic SIGSEGV is not a PASS of invalid input support.','Inherited source/generator provenance gaps unchanged; not global F1 PASS.'],recipe=['Use source fixtures at39ccac4f; run_pending.py builds only additional adapter/fixture probe and links retained16 inputs.','consolidate.py ROOT WORKTREE validates hashes and writes21 matrix cells plus13 logs.','Existing full-core and corrected edge runs reused from out/t2075-edge-diagnosis; no duplicate exhaustive bank.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');(M/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('CONSOLIDATED',len(matrix),'cells;',len(logs),'logs; candidate',expected)
