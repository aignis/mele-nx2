"""Verify one-shot outputs, immutable inputs and restoration without rerunning NROs."""
import hashlib,json,shlex,re,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3484'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan=load(O/'invocations.json');analysis=load(O/'analysis.json');assert len(analysis['runs'])==3
for item in plan['inputs']:assert sha(item['path'])==item['sha256']
restored=load(O/'restoration.json');original=load(R/'out/t3475/reference/manifest.json')
assert restored['mutable_files']==original['files']
sd=R/'out/t3471/sdmc';actual={str(p.relative_to(sd)):sha(p)for p in sd.rglob('*')if p.is_file()and not str(p.relative_to(sd)).startswith(('me1/ME1/','me1/guest_image.bin'))}
assert actual==original['files']
assert subprocess.run(['pgrep','-x','qemu-aarch64-st'],stdout=subprocess.PIPE).returncode==1,'QEMU still active'
rows=[]
for row,report in zip(plan['runs'],analysis['runs']):
 d=O/row['label'];assert sha(row['nro'])==row['nro_sha256'];start=load(d/'start.json');result=load(d/'result.json');assert result['log_sha256']==sha(d/'qemu.log')
 assert start['mutable_files']==original['files']
 assert report['loaded_library']['observed'] and report['loaded_library']['expected_sha256'].startswith('39dd0edc')
 raw=(d/'qemu.log').read_text(errors='replace');budget=re.findall(r'application budget (0x[0-9a-f]+).*heap reservation (0x[0-9a-f]+)',raw);assert budget==[('0x140000000','0x140000000')]
 assert 'HOS_AFFINITY effective cores=6 mask=0x3f' in raw
 (d/'executed-command.sh').write_text('#!/bin/sh\ncd '+shlex.quote(str(d))+'\n'+shlex.join(start['command'])+'\n')
 rows.append(dict(label=row['label'],nro_sha256=row['nro_sha256'],library_maps_observed=True,effective_budget_bytes=5368709120,heap_virtual_reservation_bytes=5368709120,rc=result['rc'],elapsed_s=result['elapsed_s'],phase_gates=report['phase_gates'],functional_pass=False,last_boot=report['last_boot'],errors=report['exact_diagnostics'],evidence={str(p.relative_to(O)):sha(p)for p in [d/'qemu.log',d/'loaded-library.json',d/'result.json',d/'start.json']}))
receipt=dict(task='T3484',status='THREE_EXACT_EXECUTIONS_OBSERVED_NO_FUNCTIONAL_PASS',e1_delivery='4b652f7b',runs=rows,sd_restored_hashes_and_absences=True,mutable_files=len(actual),nro_unchanged=True,source_commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','refs/heads/e2/t3484-memory-run'],text=True).strip(),scripts={str(p):sha(p)for p in Path(__file__).parent.glob('*.py')},analysis_sha256=sha(O/'analysis.json'),restoration_sha256=sha(O/'restoration.json'),limits=['Heap virtual reservation does not prove guest arena allocation or physical page commitment.','No LIFT_ARENA or LIFT_IMAGE evidence observed: guest arena/load gates remain unaccredited.','Vulkan failure/abort records are observations, not proof of unique causality.','No graphics/capture/closure PASS from timeout or rc=0.'])
(O/'verification.json').write_text(json.dumps(receipt,indent=2));print('VERIFIED identities, loaded library, six CPU, 5 GiB, restored',len(actual),'files including absences; NO functional PASS')
