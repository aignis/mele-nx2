"""Bind supplied Relevo review and exact-NRO ISA to E4 release receipt; no FTP."""
import hashlib,json
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3547';O.mkdir(exist_ok=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def load(p):return json.loads(p.read_text())
def ref(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
expected='72ab7bc2b4d4d5110a4f9b83e5f15b4cd03c407eaa3dd5702219100014323883'
base=R/'out/t3543/receipt.json';d=load(base);nro=Path(d['candidate']['path']);assert sha(nro)==d['candidate']['sha256']==expected and nro.stat().st_size==d['candidate']['bytes']
v=R/'out/t3541/verdict.json';b=R/'out/t3541/nro-binding.json';verdict=load(v);binding=load(b)
assert verdict['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA' and binding['status']=='PASS_ELF_NRO_EXECUTABLE_PAYLOAD_IDENTITY'
assert verdict['nro_sha256']==binding['nro_sha256']==expected
for x in verdict['artifacts']:
 p=Path(x['path'].replace('/mnt/v/','V:/'));assert sha(p)==x['sha256'] and p.stat().st_size==x['bytes']
assert sha(R/'out/t3540/check_nro.log')==verdict['check_nro_sha256']
assert sha(R/'out/t3540/switch-nx2.elf')==binding['elf_sha256']
d.update(task='T3547',base_receipt=ref(base),status='ENABLED_FOR_EXACT_EXPERIMENTAL_NRO_DELIVERY',delivery_enabled=True)
d['gates']['review']=dict(status='PASS',task='T3544',nro_sha256=expected,evidence=dict(kind='Relevo report',local_path=None,confirmed_by='Orchestrator instruction T3547',statement='T3544 favorable review for exact SHA 72ab7bc2, as explicitly supplied by orchestrator; no local review file asserted'))
d['gates']['ISA']=dict(status='PASS',task='T3541',nro_sha256=expected,evidence=[ref(v),ref(b)])
d['handoff_E4']['upload_now']=True;d['handoff_E4']['meaning']='Exact NRO eligible for separate E4 upload; this receipt performs no FTP. P53 unchanged.'
d['release_rule']='Review T3544 and ISA T3541 satisfied for this exact SHA only; ASC risk accepted under #882/P52 remains unresolved. No performance gain or synchronization correctness claimed.'
d['no_FTP']=True;d['no_recompile']=True;d['no_guide_change']=True
(O/'receipt.json').write_text(json.dumps(d,indent=2));print(json.dumps(dict(status=d['status'],candidate=d['candidate'],delivery_enabled=d['delivery_enabled'])))
