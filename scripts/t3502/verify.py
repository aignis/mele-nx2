"""Summarize one-shot candidate and control results, keeping graphics claims explicit."""
import json,hashlib
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3502'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
pre=load(O/'preflight.json');r=load(O/'result.json');control=load(R/'out/t3496/result.json');lines=(O/'qemu.log').read_text(errors='replace').splitlines()
for row in pre['checks']:
 if '/out/t3489/sdmc/' in row['path']:continue
 assert sha(Path(row['path'].replace('/mnt/v/','V:/')))==row['sha256']
rest=load(O/'restoration.json');assert rest['status']=='PASS_HASHES_AND_ABSENCES';samples=load(O/'process-samples.json');assert any('libhos_cpu.so' in s['maps'] for s in samples)
keys=['LIFT_ABORT','LIFT_IMAGE','LIFT_ARENA','RV_FRAME','RUN_END','TELEMETRY_ERROR','vk_instance','heap region reserved','LIFT_NATIVE_POLICY','fatal SIGSEGV']
observed={k:[dict(line=i+1,text=l) for i,l in enumerate(lines) if k in l][-16:] for k in keys}
assert any('0x140000000 bytes' in l for l in lines)
report=dict(task='T3502',nro_sha256=sha(R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro'),status='OBSERVED_NOT_QEMU_PASS',candidate=r,control=dict(rc=control['rc'],elapsed_s=control['elapsed_s'],observed=control['observed'],log_sha256=control['log_sha256']),observed=observed,telemetry=observed['TELEMETRY_ERROR'],loaded_library_verified=True,restoration=rest['status'],cache_identical=rest['cache_before']==rest['cache_after'],originals_unchanged=True,applicability_sha256=sha(O/'applicability.json'),new_run_files=load(O/'new-run-files.json'),limits=['#872 alternative evidence only; no functional or graphics PASS inferred from process exit.','No LIFT_IMAGE/LIFT_ARENA milestone is inferred from host reserved heap.','Native comparison is reused exact-delta evidence; not execution of this NRO on native Linux.','No FTP or physical acceptance.','Candidate rc=139 differs from control rc=0; shared assert_fail_impl entry does not establish an identical failure or extend exception #872 automatically.'])
(O/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(rc=r['rc'],elapsed_s=r['elapsed_s'],control_rc=control['rc'],restoration=report['restoration'],cache_identical=report['cache_identical'],counts={k:len(v) for k,v in observed.items()})))
