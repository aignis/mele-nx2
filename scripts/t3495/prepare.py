"""Validate prior Blackbox input proofs by exact content; no candidate acceptance."""
from pathlib import Path
import hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3495';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=R/'out/t3443/receipt.json';assert sha(old)=='88ed5ccd1425d7f5c7c95ffc0b8084d5ce484cc3658813017db073dbfa2c684f';receipt=json.loads(old.read_text())
assert receipt['status']=='PASS_INCREMENTAL_WITH_FULL_LINKED_BASE_COMPARISON'
assert sha(R/'out/t3439/T3439-N3.3-BLACKBOX-ME1.nro')==receipt['nro_sha256']
cache={}
for row in receipt['changed']:
 report=R/'out/t3443'/(row['member']+'-input.json');proof=json.loads(report.read_text())
 assert receipt['audit_sha256']==sha(R/'out/133-savedata-names-isa/audit.py')
 assert not proof['prohibited'] and not proof['observed_sme_sve']
 cache[row['sha256']]=dict(report=str(report),sha256=sha(report),decoded_words=proof['decoded_words'],reused_from='T3443 exact input SHA256; linked proof must be regenerated for T3490')
(O/'input-cache.json').write_text(json.dumps(cache,indent=2))
(O/'blackbox-reference.json').write_text(json.dumps(dict(receipt_sha256=sha(old),nro_sha256=receipt['nro_sha256'],objects=[dict(member=r['member'],sha256=r['sha256']) for r in receipt['changed']],coverage='Input ISA may be inherited only on exact SHA256. Every changed retained executable section is audited again in final T3490 ELF. T3265 supplies control boundary.'),indent=2))
print('PASS',len(cache),'reusable Blackbox input hashes; no final candidate verdict')
