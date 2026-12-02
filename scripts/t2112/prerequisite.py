"""Distinguish snapshot drift from the missing upstream IR/CFG prerequisite."""
from pathlib import Path
import subprocess,json,hashlib,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2112-portable-sharp-fetch'); U=Path('/home/icasula/e3-t5-f952-20261123/upstream'); W=Path('/tmp/me1-build/t2112'); L=Path('/mnt/v/masseffect/me1-sw2'); C='1cf28cbc96c062a255e25f319026d1eb86721237'; B='17feab403969d90aca6a0e206d6b1325fe2f4a70'; P='2651debdd096fb6e39f2cfe65b6411bbad89580f'
def git(r,*a): return subprocess.check_output(['git','-C',str(r),*a],stderr=subprocess.DEVNULL)
sha=lambda b:hashlib.sha256(b).hexdigest()
path='shader_recompiler/ir/opcodes.inc'; upstream=git(U,'show',C+':src/'+path); parent=git(U,'show',C+'^:src/'+path); local=git(L,'show',B+':renderer/base133/base/'+path)
for name,data in [('local',local),('parent',parent),('upstream',upstream)]: (W/(name+'.inc')).write_bytes(data)
p=subprocess.run(['git','merge-file','-p',str(W/'local.inc'),str(W/'parent.inc'),str(W/'upstream.inc')],capture_output=True,cwd=str(W)); assert p.returncode==0,p.stderr
(O/'candidate'/path).write_bytes(p.stdout); assert b'OPCODE(Identity,' in p.stdout
shutil.copy2(O/'compile-results.json',O/'snapshot-compile-results.json')
for name in ['resource_discover_pass','flatten_extended_userdata_pass','resource_patching_pass']: shutil.copy2(O/(name+'.log'),O/(name+'.snapshot.log'))
# Preserve prerequisite code, history and exact public API split for investigator review.
files=['src/shader_recompiler/ir/value.h','src/shader_recompiler/ir/microinstruction.h','src/shader_recompiler/ir/basic_block.h','src/shader_recompiler/ir/program.h','src/shader_recompiler/recompiler.cpp']
rows=[]
for f in files:
    data=git(U,'show',P+':'+f); d=O/'prerequisite'/f;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(data);rows.append(dict(path=f,sha256=sha(data)))
(O/'prerequisite.patch').write_bytes(git(U,'show','--format=email',P))
value=git(L,'show',B+':renderer/base133/base/shader_recompiler/ir/value.h').decode(); newer=git(U,'show',P+':src/shader_recompiler/ir/value.h').decode()
assert 'TryInst()' not in value and 'TryInst()' in newer
record=dict(base_commit=B,upstream_commit=C,prerequisite_commit=P,opcode_merge_clean=True,identity_retained=True,old_value_has_try_inst=False,old_value_has_try_inst_recursive='TryInstRecursive()' in value,upstream_value_has_try_inst=True,prerequisite_files=rows,prerequisite_patch_sha256=sha((O/'prerequisite.patch').read_bytes()),limitation='Snapshot Opcode::Identity errors are drift, not evidence that the full prerequisite must be ported. The fresh compile retains Identity and isolates missing IR APIs. No claim that entire #4906 is necessary or sufficient.',ready=False)
(O/'prerequisite.json').write_text(json.dumps(record,indent=2));print(json.dumps(record))

