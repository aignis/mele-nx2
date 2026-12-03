"""Bind approved package to completed FTP/SIZE receipt without uploading twice."""
from pathlib import Path
import json,hashlib,shutil
W=Path(__file__).resolve().parents[2];M=W/'metadata/tasks/T2567';p=json.loads((M/'package.json').read_text());f=json.loads((M/'ftp.json').read_text());sha=lambda x:hashlib.sha256(Path(x).read_bytes()).hexdigest()
assert p['review']['task']=='T2577'and p['review']['status']=='PASS'and p['isa']['status']=='PASS_INCREMENTAL_ISA_ONLY'
assert f['verification']and f['bytes']==f['remote_size']==p['candidate']['bytes']==122699832
assert f['sha256']==p['candidate']['sha256']==sha(p['candidate']['local'])
assert {'F4-ME1.nro','133-savedata-names-ME1.nro','F4-22-owners-ME1.nro'}<=set(f['inventory']['switch'])
p.update(status='DELIVERED_SIZE_PASS',ftp_opened=True,ftp_receipt='metadata/tasks/T2567/ftp.json',ftp_receipt_sha256=sha(M/'ftp.json'),space_free={d:shutil.disk_usage(d+':/').free for d in ['C','V']})
(M/'package.json').write_text(json.dumps(p,indent=2)+'\n')
D=W/'metadata/tasks/T2566';D.mkdir(exist_ok=True)
r=dict(task='T2566',status='DELIVERED_WITH_MANDATORY_T2567',package='metadata/tasks/T2567/package.json',package_sha256=sha(M/'package.json'),candidate=p['candidate'],review=p['review'],isa=p['isa'],check_nro='PASS_STRUCTURAL',qemu='PASS_QEMU_ARM64_CONTROLLED_CP',ftp_size=f['remote_size'],reference_preserved=['F4-ME1.nro','133-savedata-names-ME1.nro'],t2550_cleanup=dict(status='NOT_EXECUTED_APPROVAL_REJECTED',error='CreateProcess rejected: rejected by user',canonical_commit='8522e9de583e28cd65a7a08e8ab5fd058dbf898d',old_alias_commit='79c3f771b08bd855e095c99195cad4f55a01141f',d2_preserved='8f987b1f986d17960365e46cc3f877477b68ee23',plan='Preserve old aliases under reserva/t2550-g1-con-d2; normalize e2/t2550-g1-collect and entrega/2550-g1-collect to canonical commit with exact leases; no branch/worktree deletion'))
(D/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('DELIVERED_SIZE_PASS',f['remote_size'])
