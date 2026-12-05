"""Prepare immutable commands; bind only after E1 delivers validated memory library."""
import argparse,hashlib,json,shlex
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3484'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2))
a=argparse.ArgumentParser();a.add_argument('--library');a.add_argument('--receipt');a.add_argument('--budget');a.add_argument('--validated-by-e1',action='store_true');args=a.parse_args()
assert not (O/'execution-started.json').exists(),'One-shot execution already started'
O.mkdir(exist_ok=True)
plan=load(R/'out/t3475/invocations.json');plan['task']='T3484';plan['status']='WAITING_VALIDATED_MEMORY_LIBRARY';plan['parent_invocations_sha256']=sha(R/'out/t3475/invocations.json')
plan['inputs']=[i for i in plan['inputs'] if '/t3468/' not in i['path']]
plan['affinity_prerequisite']='Common six-core affinity; effective readback must be observed again'
plan['graphics_dependency']='Not accredited; timeout and rc=0 are not PASS'
bound=bool(args.library)
if bound:
 assert args.receipt and args.budget and args.validated_by_e1,'Receipt, explicit memory budget and E1 validation required'
 lib=Path(args.library);receipt=Path(args.receipt)
 recipe=dict(library_sha256=sha(lib),loader_sha256=sha(R/'out/t2130-qemu/loader/src/hosrun'),qemu_sha256=sha('/usr/bin/qemu-aarch64-static'))
 old=load(R/'out/t3468/recipe.json')
 assert recipe['loader_sha256']==old['loader_sha256'] and recipe['qemu_sha256']==old['qemu_sha256'],'Runner changed: not the authorized common runner'
 save(O/'binding.json',dict(validated_by_e1=True,library=str(lib),receipt=str(receipt),receipt_sha256=sha(receipt),budget=args.budget,affinity_cores=6,recipe=recipe))
 plan['status']='READY_VALIDATED_LIBRARY_BOUND';plan['inputs'] += [dict(path=str(x),sha256=sha(x))for x in [lib,receipt,O/'binding.json']]
for row in plan['runs']:
 assert sha(row['nro'])==row['nro_sha256']
 row['cwd']=str(O/row['label']);d=Path(row['cwd']);d.mkdir(exist_ok=True)
 row['command']=[('LD_LIBRARY_PATH='+str(O/'common') if x.startswith('LD_LIBRARY_PATH=') else x)for x in row['command']]
 row['environment']['LD_LIBRARY_PATH']=str(O/'common')
 row['environment']['HOS_BANK_MEMORY_SIZE']='0x140000000'
 idx=row['command'].index(str(R/'out/t2130-qemu/loader/src/hosrun'));row['command'][idx:idx]=['-E','HOS_BANK_MEMORY_SIZE=0x140000000']
 # A pending command fails closed instead of silently running the previous shim.
 command=shlex.join(row['command']) if bound else "printf '%s\\n' 'WAITING_VALIDATED_MEMORY_LIBRARY' >&2; exit 78"
 (d/'run-command.sh').write_text('#!/bin/sh\nset -eu\ncd '+shlex.quote(str(d))+'\n'+('exec ' if bound else '')+command+'\n')
save(O/'invocations.json',plan)
print(plan['status'], 'three NRO identities verified; 240s + 5s grace; no execution')
