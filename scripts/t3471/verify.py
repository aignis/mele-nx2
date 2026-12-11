"""Read-only WSL verification of the prepared exact-NRO invocation."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3471';d=json.loads((O/'invocation.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for row in d['inputs']:assert sha(row['path'])==row['sha256'],row['path']
save=json.loads((O/'sdmc/me1/savedata/manifest.sha256.json').read_text())
for row in save['files']:
 assert row['complete']and row['verified'];relative=row['remote'].removeprefix('/me1/savedata/');assert sha(O/'sdmc/me1/savedata'/relative)==row['sha256']
prior=json.loads((R/'out/t3454/receipt.json').read_text());loader=R/'out/t2130-qemu/loader/src/hosrun';assert sha(loader)==prior['loader']['sha256']
assert b'HOS_INPUT_SCRIPT'in (R/'out/t2130-qemu/loader/shims/hos_input/libhos_input.so').read_bytes()
assert 'exit'not in (O/'input.txt').read_text();assert d['command'][0:4]==['timeout','--signal=TERM','--kill-after=5s','240s'];assert d['command'][-1].endswith('/out/t3457/T3457-JOINT-ME1.nro')
assert d['environment']['HOS_INPUT_SCRIPT']==str(O/'input.txt')
subprocess.run(['sh','-n',str(O/'run-command.sh')],check=True)
qemu=Path(d['command'][4]);assert qemu.is_file()
result=dict(task='T3471',status='PASS_INPUT_AND_COMMAND_CHECKS_NOT_EXECUTED',invocation_sha256=sha(O/'invocation.json'),script_sha256=sha(O/'run-command.sh'),qemu_sha256=sha(qemu),retained_loader_sha256=sha(loader),T3454_receipt_sha256=sha(R/'out/t3454/receipt.json'),dependencies=d['dependencies'],save_manifest_files_verified=len(save['files']),functional_pass=False,automatic_exit_observed=False)
(O/'checks.json').write_text(json.dumps(result,indent=2));print(result['status'])
