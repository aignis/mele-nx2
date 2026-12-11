"""Bind T2409 artifacts to prior object audit, independent QEMU and exact references."""
from pathlib import Path
import json,hashlib,shutil,datetime,subprocess
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2409-fp'
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
config=read(R/'out/t2181-f2/configuration.json');assert win(config['asset']).read_bytes()==b'0\n'
shutil.copy2(win(config['asset']),O/win(config['asset']).name)
reference=read(R/'out/t2328-af-variant/thor-manifest.json');assert reference['binary']['sha256']=='e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3'
assert sha(win(reference['binary']['path']))==reference['binary']['sha256']
v=read(O/'verification.json');v['configuration']=config;v['reference_Thor_ELF_sha256']=reference['binary']['sha256'];links=read(O/'link-index.json');audit=read(R/'out/t2399-fp-isa/verification.json')
for n,r in v['artifacts'].items():assert sha(O/n)==r['sha256']
assert audit['status']=='PASS_INCREMENTAL_OBJECTS_ONLY_FINAL_BINDING_PENDING'
assert sha(R/'out/t2382-t2388-fp-candidate/delivery.json')==audit['candidate_manifest_sha256']
for r in audit['changed_objects']:
 assert sha(win(r['path']))==r['sha256']
 assert links['switch']['inputs'][r['path']]==links['linux']['inputs'][r['path']]==r['sha256']
 assert sha(win(r['audit_result']))==r['audit_result_sha256']
q=read(O/'qemu/bank-result.json');f=read(O/'qemu/fault-result.json');assert q['status']=='PASS_DIRECTED_BANK' and f['status']=='PASS'
v.update(QEMU=dict(status='PASS',states_per_mode=q['states_per_mode'],fault_observations_per_mode=f['samples_per_mode'],bank_sha256=sha(O/'qemu/bank-result.json'),fault_sha256=sha(O/'qemu/fault-result.json')),ISA_object_audit_sha256=sha(R/'out/t2399-fp-isa/verification.json'),probes_sha256=sha(O/'probe-proof.json'),link_index_sha256=sha(O/'link-index.json'),space_free_bytes={x:shutil.disk_usage(x+':/').free for x in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),limits=['Directed instruction-class QEMU bank, not full game emulation','Final executable relocation/libgcc and ELF/NRO ISA binding pending single review','No Thor or FTP; no physical performance acceptance'])
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
M=W/'metadata/tasks/T2409';M.mkdir(parents=True,exist_ok=True)
for n in ['verification.json','link-index.json','probe-proof.json']:shutil.copy2(O/n,M/n)
print(json.dumps(v['artifacts'],indent=2))
