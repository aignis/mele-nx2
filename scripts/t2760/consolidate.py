from pathlib import Path
import hashlib,json,subprocess
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2760';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text())
v=read(O/'verification.json');i=read(O/'identity.json');review=read(O/'review.json');isa=read(O/'isa/receipt.json')
for n,a in v['artifacts'].items():assert sha(O/n)==a['sha256']
for p,h in i['selected'].items():assert sha(p)==h
for p,h in i['loads'].items():assert sha(p)==h
assert len(i['archive_members'])==187 and sum(x['replaced']for x in i['archive_members'])==2
assert all(x['base']==x['selected']for x in i['archive_members']if not x['replaced'])
assert i['collector_direct'] and 'r0v3_capture.o'not in {x['member']for x in i['archive_members']}
assert isa['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED';assert review['status']=='BLOCKED_VISIBLE_SELFCHECK'
q=read(O/'qemu-reused.json');assert q['status']=='PASS_DIRECTED_PRIMITIVES_REUSED'
rec=dict(task='T2760',status='BLOCKED_VISIBLE_SELFCHECK',eligible_for_upload=False,nro=str(O/'T2760-CP-capture.nro'),artifacts=v['artifacts'],composition_pin=i['composition_pin'],source_commit=i['source_commit'],archive=dict(members=187,replaced=2,unchanged_sha256=185,sha256=sha(O/'libvideocore-t2760.a'),collector_direct=True,old_50bc8981_archive_reused=False),gates=dict(link='PASS',check_nro='PASS',qemu=dict(path=str(O/'qemu-reused.json'),sha256=sha(O/'qemu-reused.json'),scope=q['limits']),isa=dict(path=str(O/'isa/receipt.json'),sha256=sha(O/'isa/receipt.json')),unique_review=dict(path=str(O/'review.json'),sha256=sha(O/'review.json'),author=review['author'])),blocker=review.get('blocker',review.get('visible_selfcheck',{})),blocker_summary='Permanent #761 requires visible and functional initial/final status/error retained until user acknowledgement; CP collector reports to stderr only, invalid/absent config returns silently. No diagnostic upload authorized.',frozen_input_receipts=i['frozen'],loads=i['loads'],identity_sha256=sha(O/'identity.json'),recipe='python3 scripts/t2760/compose.py; python3 scripts/t2760/isa.py; scripts/t2745/compose.py temporal delegates to pinned composition',adapter_T2755_dependency=False,owners_reproduced=False,limits='CP diagnostic only, not Vulkan replay; inherited source-object provenance partial; no physical correctness/performance claim; no FTP')
(O/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(rec['status'],rec['artifacts']['T2760-CP-capture.nro']['sha256'])
