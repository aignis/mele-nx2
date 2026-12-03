"""Verify preserved directed evidence and emit the task receipt."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
O=Path('V:/masseffect/me1-sw2/out/t2371-fp-flags');G=Path('C:/src/PS4Recomp-t2350-e3');W=Path(__file__).resolve().parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
C='158f436541bc1612b6ec14ced57d9d518d8aba42'
identity=json.loads((O/'source-identity.json').read_text());assert identity['commit']==C
for p,h in identity['raw_git_blob_sha256'].items():assert sha(O/'frozen'/p.replace('/','_'))==h
bank=json.loads((O/'bank-result.json').read_text());fault=json.loads((O/'fault-result.json').read_text())
for r in (bank,fault):
 for name,h in r['outputs'].items():assert sha(O/name)==h
assert bank['source_sha256']==sha(Path(__file__).with_name('bank.py'))
assert bank['cases']==176 and bank['states_per_mode']==17600 and fault['samples_per_mode']==128
assert (O/'off.bin').read_bytes()==(O/'on.bin').read_bytes()==(O/'native.bin').read_bytes()
assert (O/'off-nzcv.bin').read_bytes()==(O/'on-nzcv.bin').read_bytes()
assert (O/'fault-off.bin').read_bytes()==(O/'fault-on.bin').read_bytes()==(O/'fault-native.bin').read_bytes()
for p in ['go.log','vet.log','escape.log']:assert (O/p).exists()
assert '--- FAIL:' not in (O/'go.log').read_text()
counts=json.loads((O/'census.json').read_text())['counts'];assert counts['affected_sites']==199 and counts['pf_stores_removed']==199 and counts['af_stores_removed']==75
remote=subprocess.check_output(['git','-C',str(G),'ls-remote','aignis','refs/heads/entrega/t2371-fp-flags'],text=True).split()[0];assert remote==C
prior=subprocess.check_output(['git','-C',str(G),'ls-remote','aignis','refs/heads/entrega/t2350-call-observers'],text=True).split()[0];assert prior=='5e3f6dd163e0f550bd4fb2be3a10176e1fca93f3'
receipt=dict(task='T2371',status='PASS_ISOLATED_CANDIDATE_NOT_PERFORMANCE_ACCEPTANCE',generator=dict(commit=C,remote_sha256=None,remote_commit=remote,upstream_origin_unchanged=subprocess.check_output(['git','-C',str(G),'remote','get-url','origin'],text=True).strip(),published_prerequisite=prior),project_base='79c4dc75ff279f7f65c334cbfcb48697523bfe03',census_reuses='T2360/706f73b2298c67d4928fbe246189133a9a862223',counts=counts,states_per_mode=17600,fault_observations_per_mode=128,contract=[
'PF and AF are gated independently by existing dead annotations plus an additional bounded all-path overwrite proof. No new annotations or ABI-dead assumptions.',
'Only non-faulting register instructions and direct branches not reading PF/AF can precede a killing register instruction. Memory, calls, unknown operations, FP operations, parity readers, unresolved edges and budget exhaustion retain pending materialization.',
'FCMP, AXFLAG, getter, NZCV convention, comparison loads, SIMD and baseline exception behavior are retained. x87 caller remains conservative.',
'Host context returned by the existing getter must remain valid writable storage. Invalid host context and asynchronous inspection of intermediate guest PCs are outside this contract; getter is never removed.'
],limits=[
'Native differential covers masked x86 FP exceptions. ARM FPCR/FPSR match baseline for qNaN/sNaN; this does not establish or repair baseline unmasked x86 exception semantics (COMISS/FCMP distinction).',
'LAHF AF after TEST is x86 undefined; that AH bit is excluded from native comparison. All defined final flags are compared.',
'No corpus regenerated, NRO linked, F4 modified, Thor run or physical performance measured. 199 static affected sites are candidate coverage, not execution frequency or optimization acceptance.'
],recipe=['python scripts/t2371/run.py','wsl -d Ubuntu -- python3 -c "import runpy; runpy.run_path(<absolute Linux path to scripts/t2371/bank.py>); runpy.run_path(<absolute Linux path to scripts/t2371/fault.py>)"','python scripts/t2371/verify.py'],evidence_root=str(O),artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.suffix in ('.json','.bin','.log')},scripts={p.name:sha(p) for p in Path(__file__).parent.iterdir() if p.is_file()},space_free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']},verified_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/t2371/verification.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS receipt',p)
