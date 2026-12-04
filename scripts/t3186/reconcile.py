"""Reconcile untouched T3157 receipt with Git blob and delivered reader bytes."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3186';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];sha=lambda b:hashlib.sha256(b).hexdigest()
receipt_blob=subprocess.check_output(G+['show','bdb3e284:metadata/tasks/T3157/receipt.json']);receipt=json.loads(receipt_blob)
blob=subprocess.check_output(G+['show','bdb3e284:scripts/t3157/read.py']);used=(W/'scripts/t3157/read.py').read_bytes()
expected=receipt['format']['reader_sha256'];lf=blob.replace(b'\r\n',b'\n')
variants=dict(git_blob=blob,LF=lf,CRLF=lf.replace(b'\n',b'\r\n'),BOM_LF=b'\xef\xbb\xbf'+lf,BOM_CRLF=b'\xef\xbb\xbf'+lf.replace(b'\n',b'\r\n'),used=used)
matches=[k for k,v in variants.items() if sha(v)==expected]
assert matches==['CRLF'] and used==blob, 'Reader content changed; repeat actual row validation'

result=dict(task='T3186',receipt_original_sha256=sha(receipt_blob),declared=expected,hashes={k:sha(v) for k,v in variants.items()},declared_matches=matches,used_equals_git_blob=used==blob,used_equals_git_LF=used.replace(b'\r\n',b'\n')==lf,receipt_preserved=True,conclusion='Only LF/CRLF; T3181 reader exactly equals delivered Git blob; no code difference')
(O/'original-receipt.json').write_bytes(receipt_blob)
(O/'correspondence.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

