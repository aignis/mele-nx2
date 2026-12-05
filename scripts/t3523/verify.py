"""Revalidate unchanged CP diagnostic candidate and retained directed evidence."""
import hashlib,json,subprocess,sys
from pathlib import Path
R=Path('V:/masseffect/me1-sw2') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2')
O=R/'out/t3523';O.mkdir(exist_ok=True)
def path(p):
 return Path(p.replace('/mnt/v/','V:/')) if sys.platform=='win32' else Path(p)
def sha(p):
 h=hashlib.sha256()
 with path(str(p)).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def load(p):return json.loads(path(str(p)).read_text())
def evidence(p):return dict(path=str(p),sha256=sha(p))
D=R/'out/t3457';nro=D/'T3457-JOINT-ME1.nro';selection=D/'link-selection.json'
assert sha(nro)=='24da1132807b6817baf1dc65cb46b7cacdb7f7735294e2729ee1d616697ad809'
assert sha(selection)=='ff13158e06c63766440ec683bf0759656ce75973c39b6fe017cc9f54f7691673'
isa=load(R/'out/t3461/receipt.json');assert isa['nro_sha256']==sha(nro) and isa['selection_sha256']==sha(selection)
assert isa['elf_sha256']==sha(D/'switch-nx2.elf')
assert 'RESULT: PASS' in (D/'check_nro.log').read_text()
bank=load(D/'reader-tests.json');cases=[]
for c in bank['cases']:
 for p,h in c['originals'].items():assert sha(p)==h,p
 life=c['lifecycle'];assert life['auto_exit'] and life['closed'] and life['result_presented'] and life['finalized']==1
 hud=path(c['hud_original']).read_text();assert all('phase='+p in hud for p in ['1','3','5'])
 spec=load(c['spec']);reader=load(c['full_reader'])
 success=c['case'] in ['complete','consumed-success']
 assert reader['acquisition_control']['eligible']==success
 assert not reader['complete'] # Physical scene is deliberately unknown.
 if success:assert reader['core_complete'] and reader['clock_coverage']
 cases.append(dict(case=c['case'],acquisition_eligible=success,lifecycle=life,hud=evidence(path(c['hud_original']))))
negative=load(D/'identity-negative.json');assert negative['status']=='PASS' and len(negative['cases'])==6
collect=sorted({path(v).name for k,v in load(D/'complete-spec.json').items() if k.endswith(('_log','_trace')) and isinstance(v,str)})
collect+=['*.bin','*.bin.*.json','scene.ppm','scene.json','scene-mark.json','present-waits.jsonl','session.json','all other files in the exact run directory']
receipt=dict(task='T3523',status='READY_FOR_REVIEW_UNCHANGED_DIAGNOSTIC',nro=evidence(nro),selection=evidence(selection),elf=evidence(D/'switch-nx2.elf'),ISA=evidence(R/'out/t3461/receipt.json'),check_nro=evidence(D/'check_nro.log'),directed_reader=evidence(D/'reader-tests.json'),identity_negative=evidence(D/'identity-negative.json'),cases=cases,source_binding=evidence(D/'bank-source-binding.json'),provenance='PARTIAL_DIAGNOSTIC: inherited objects conserved by hash, not full source attribution',bank_uncovered_consumers=load(D/'bank-source-binding.json')['uncovered_consumers'],recomposition=False,console=dict(config_path='/switch/me1-r0v3.cfg',config='3\n',hud='enabled',sequence='Separate diagnostic launch; one marker starts joint coordinator; OFF benchmarks are separate launches',expected='config=51 mode=6; 3 admitted/completed tickets and RV_FRAME C0..C3; all 11 writers closed; RUN_END; result and automatic launcher return',collect_directory='/me1/runs/<NRO-build-id>/<actual-console-run-id>/',collect=collect,reader='python3 scripts/t3299/read.py <console-spec.json> <console-result.json>; spec bound to actual build/run/marker/generation and this NRO SHA; bank spec is an example, never physical evidence'),limits=['No graphical PC PASS required or claimed. Switch validates final graphical route and HUD legibility.','Controlled producer bank is not final NRO execution.','No physical acquisition, scene readiness or performance improvement claimed.','Acquisition success, visual validity and contextual identification are separate.','Missing C3, losses, foreign identity or incomplete writers must reject complete evidence.','30s joint timeout, 10s transition/drain limits; blocked pending writers prevent safe exit and must be reported, never assumed closed.','Read entire console run after exit; verify sizes/hashes and archive with tools/sw2_ftp RNFR/RNTO per #739.'])
(O/'readiness.json').write_text(json.dumps(receipt,indent=2));print('PASS unchanged identity, ISA binding, 8 lifecycle cases, 6 identity rejections; no physical PASS')
