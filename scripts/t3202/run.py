"""Reconcile exact tested, staged and Git blob bytes; never opens FTP."""
import ast,hashlib,json,subprocess
from pathlib import Path
repo=Path(__file__).resolve().parents[2];out=Path('out/t3202');out.mkdir(parents=True,exist_ok=True)
commit='5fa27811c5f918511be77ce70f8ea8f201012bf9'
blob=subprocess.check_output(['git','-C',str(repo),'show',commit+':tools/sw2_ftp'])
work=(repo/'tools/sw2_ftp').read_bytes();batch=Path('out/t3201/sw2_ftp').read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
old=json.loads(Path(json.loads(Path('out/t3200/latest.json').read_text())['receipt']).read_text())
assert sha(work)==old['tool_sha256']
assert batch==blob
assert work.replace(b'\r\n',b'\n')==blob
assert ast.dump(ast.parse(work))==ast.dump(ast.parse(batch))
receipt=dict(result='PASS',commit=commit,tested_worktree=dict(path=str(repo/'tools/sw2_ftp'),sha256=sha(work),bytes=len(work),crlf=work.count(b'\r\n')),batch=dict(path='out/t3201/sw2_ftp',sha256=sha(batch),bytes=len(batch),crlf=batch.count(b'\r\n')),blob=dict(sha256=sha(blob),bytes=len(blob)),batch_equals_blob=True,only_difference='CRLF in tested Windows working tree versus LF in committed blob and staged batch',normalized_bytes_equal=True,python_ast_equal=True,executable_content_changed=False,original_six_cases_receipt=json.loads(Path('out/t3200/latest.json').read_text())['receipt'],six_case_rerun_required=False,ftp_opened=False)
(out/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
