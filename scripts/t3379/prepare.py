"""Stage isolated N1.1 on the immutable 100-second OFF control; no link before final Switch handoff."""
import hashlib,json,subprocess,shlex,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3379';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
G=['git','--git-dir='+str(R/'.git')]
integration=subprocess.check_output(G+['rev-parse','refs/heads/integration/me1'],text=True).strip()
base=json.loads((R/'out/t3264/link-selection.json').read_text());delivery=json.loads((R/'out/t3264/delivery.json').read_text())
for row in delivery['files']:assert sha(row['path'])==row['sha256']
for path,digest in base['selected']['switch'].items():assert sha(path)==digest,path
members={}
for name in ['lift_threads.o','sw_libc_shims.o']:
 matches=[(p,h)for p,h in base['selected']['switch'].items()if Path(p).name==name];assert len(matches)==1,(name,matches);members[name]=dict(path=matches[0][0],sha256=matches[0][1])
# Prepared control link is never executed as a candidate; final object paths must replace exactly two inputs.
cmd=base['commands']['switch'].copy();cmd[cmd.index('-o')+1]='/mnt/v/masseffect/build/t3379/switch.elf';cmd=[('-Wl,-Map,/mnt/v/masseffect/build/t3379/switch.map'if a.startswith('-Wl,-Map,')else a)for a in cmd]
(O/'control-link-template.sh').write_text('#!/bin/sh\n# TEMPLATE ONLY: contains control objects; not a candidate.\nset -eu\n'+shlex.join(cmd)+'\n')
(O/'baseline-selection.json').write_text(json.dumps(base,indent=2)+'\n')
verify=json.loads(subprocess.check_output(G+['show','ebc688f2:metadata/tasks/T3359/verification.json']))
assert verify['status']=='DIRECTED_QEMU_PASS_AWAITING_EXACT_BASE_NRO_IME'
inputs=[]
for name in ['lift_threads','sw_libc_shims']:
 p=R/'out/t3359'/(name+'.receipt.json');receipt=json.loads(p.read_text());assert '-DME1_HOST_BENCH'in receipt['command'];inputs.append(dict(receipt=str(p),sha256=sha(p),platform='Thor/Linux; excluded'))
result=dict(task='T3379',status='STAGED_AWAITING_E1_FINAL_SWITCH_OBJECTS',integration_commit=integration,base_source_commit=delivery['source_commit'],control_nro=delivery['files'][-1],control_selection_sha256=sha(R/'out/t3264/link-selection.json'),replace_only=members,renderer_archive_unchanged=base['archive'],autobench='Exact T3264/T3374 OFF 100000 ms; same selected timer, session, overlay and exit objects',excluded_thor_objects=inputs,e1_verification=verify,required=['E1 definitive accepted delta and Switch objects with compile receipts','E1 remaining IME/eight-pair gate disposition','Verify source/header blobs and selected object hashes; replace exactly declared two objects','Clean run-link, package, check_nro, object comparison and candidate QEMU binding','Publish final ELF/NRO hashes for independent review and incremental ISA'],nro_produced=False,t3350_untouched=True,configuration_modified=False,disk_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v']})
(O/'staging.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],integration,'control',result['control_nro']['sha256'])
