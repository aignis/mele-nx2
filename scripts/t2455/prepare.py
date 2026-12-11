"""Prepare local delivery only. Never imports FTP or executes the recorded command."""
from pathlib import Path
import hashlib,json
ROOT=Path('V:/masseffect/me1-sw2')
SHA='054db359aed37359cefea2b68b6942e8b6fdcee2a7c33b82835f1afbb5d640f3'
def main():
 nro=ROOT/'out/t2438-f4-switch/F4-ME1.nro'
 assert nro.stat().st_size==122675256 and hashlib.sha256(nro.read_bytes()).hexdigest()==SHA
 source=ROOT/'.relevo/trazas/60da2d00-2026-12-03T10-43-25.md'
 text=source.read_text(encoding='utf-8');start=text.index('ESTADO: hecho (T2446).');end=text.index('\n\n_',start)
 review=dict(task='T2446',author='Investigador',recorded_by='Ejecutor 2 / T2455',review_repeated=False,nro_sha256=SHA,source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),transcription=text[start:end],verdict='experimental_candidate_no_new_correctness_blockers_in_reviewed_scope',performance_accepted=False,closes_4_2_or_4_3=False)
 p=Path('metadata/tasks/T2446');p.mkdir(parents=True,exist_ok=True);(p/'review.json').write_text(json.dumps(review,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 isa=Path('metadata/tasks/T2440/receipt.json');assert json.loads(isa.read_text())['NRO_sha256']==SHA
 out=ROOT/'out/t2455-local-delivery';out.mkdir(exist_ok=True)
 command=['python','tools/sw2_ftp','--host','192.168.1.36','--port','5000','put',str(nro),'/switch/F4-ME1.nro','--receipt',str(out/'ftp-receipt.json')]
 delivery=dict(task='T2455',status='BLOCKED_PENDING_ACTIVE_STRESS_AND_FINAL_THOR2',upload_authorized=False,connect_performed=False,canonical_nro=str(nro),remote='/switch/F4-ME1.nro',bytes=122675256,sha256=SHA,review='metadata/tasks/T2446/review.json',isa=dict(path=str(isa),sha256=hashlib.sha256(isa.read_bytes()).hexdigest(),status='PASS_ISA_ONLY_INCREMENTAL_FINAL_BINDING'),blocking_gates={'active_ARM_stress_with_witnesses':'PENDING','final_comparable_THOR2_vs_F3_AF':'PENDING'},prepared_command_argv=command,command_must_not_run='Until both blocking gates are evidenced for this exact candidate',fallback_port=1337,remote_verification='tools/sw2_ftp put verifies SIZE; no redownload',limits='Review permits experimental candidate only; no performance acceptance; no closure of 4.2/4.3; exclusion/reentry/audio coverage limited',packaging='Manifest references canonical NRO; no duplicate binary')
 (out/'delivery.json').write_text(json.dumps(delivery,indent=2)+'\n')
 p=Path('metadata/tasks/T2455');p.mkdir(parents=True,exist_ok=True);(p/'receipt.json').write_text(json.dumps(delivery,indent=2)+'\n')
 print('PASS local NRO hash/size and ISA binding; T2446 transcribed with author; two blocking gates PENDING; FTP not invoked')
if __name__=='__main__':main()
