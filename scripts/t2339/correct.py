"""Metadata-only erratum; original T2328 receipts and artifacts remain immutable."""
from pathlib import Path
import hashlib,json,subprocess
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2339-provenance-eol';O.mkdir(exist_ok=True,parents=True)
M=R/'out/t2328-af-variant/generator-sources.json';m=json.loads(M.read_text());G=Path(m['repository']);S=Path(m['source_snapshot']);sha=lambda b:hashlib.sha256(b).hexdigest()
originals=[M,R/'out/t2328-af-variant/generation.json',R/'out/t2328-af-variant/delivery-manifest.json',R/'out/t2328-af-variant/publication.json']
original_hashes={str(p.relative_to(R)):sha(p.read_bytes()) for p in originals}
rows=[]
for row in m['files']:
 path=row['path'];used=(S/path).read_bytes();assert sha(used)==row['sha256']==row['blob_sha256']
 blob=subprocess.check_output(['git','-C',str(G),'cat-file','blob',m['commit']+':'+path])
 changed=blob!=used
 if changed:assert blob.replace(b'\n',b'\r\n')==used,(path,'not exact LF->CRLF')
 rows.append(dict(path=path,git_commit=m['commit'],git_blob_sha256=sha(blob),used_bytes_sha256=sha(used),original_declared_blob_sha256=row['blob_sha256'],transformation='LF->CRLF' if changed else 'identity',snapshot=str(S/path)))
affected=[r for r in rows if r['transformation']=='LF->CRLF'];go=[r for r in affected if r['path'].endswith('.go') or Path(r['path']).name in ['go.mod','go.sum']];assert len(go)==143
assert all(sha(p.read_bytes())==original_hashes[str(p.relative_to(R))] for p in originals)
review=R/'metadata/tasks/T2333/review.json'
result=dict(task='T2339',status='METADATA_ERRATUM_ONLY',global_provenance_exact=False,generator_commit=m['commit'],corrects=dict(manifest=str(M.relative_to(R)),sha256=original_hashes[str(M.relative_to(R))],field='files[].blob_sha256',meaning='Original field hashes archive/snapshot bytes, not necessarily raw committed blob bytes; use git_blob_sha256 in this erratum.'),affected_Go_module_files=len(go),affected_all_files=len(affected),checked_files=len(rows),files=rows,original_receipts_preserved=original_hashes,review=dict(path=str(review.relative_to(R)),sha256=sha(review.read_bytes())),limits=['Metadata correction only; no compilation, regeneration, relink, NRO modification or new functional gate.','Exact transformed-byte equivalence does not establish global exact provenance.','Original compiler and delivery receipts retain their original bytes; consumers must apply this linked erratum.'])
(O/'erratum.json').write_text(json.dumps(result,indent=2)+'\n')
D=W/'metadata/tasks/T2339';D.mkdir(exist_ok=True,parents=True)
(D/'provenance-correction.json').write_text(json.dumps(dict(task='T2339',status=result['status'],global_provenance_exact=False,generator_commit=m['commit'],affected_Go_module_files=len(go),affected_all_files=len(affected),original_receipts_preserved=original_hashes,erratum=dict(path='out/t2339-provenance-eol/erratum.json',sha256=sha((O/'erratum.json').read_bytes())),review=result['review'],instruction='Apply erratum alongside original T2328 receipts; raw Git blob hash differs from used-byte hash for LF->CRLF entries. No original receipt is replaced.'),indent=2)+'\n')
print('METADATA_ONLY',len(go),'Go/module affected;',len(affected),'total;',len(rows),'checked; originals unchanged')
