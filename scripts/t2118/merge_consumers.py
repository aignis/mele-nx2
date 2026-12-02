"""Merge only upstream #4782 deltas for remaining shader producers/consumers."""
from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');C=O/'candidate';W=Path('/tmp/me1-build/t2118/merges');W.mkdir(parents=True,exist_ok=True);U='/home/icasula/e3-t5-f952-20261123/upstream';L='/mnt/v/masseffect/me1-sw2';B='17feab403969d90aca6a0e206d6b1325fe2f4a70';UP='1cf28cbc96c062a255e25f319026d1eb86721237'
def git(r,*a):return subprocess.check_output(['git','-C',r,*a],stderr=subprocess.DEVNULL)
paths=['frontend/translate/scalar_flow.cpp','frontend/translate/vector_memory.cpp','ir/ir_emitter.cpp','ir/passes/constant_propagation_pass.cpp','ir/passes/readlane_elimination_pass.cpp','ir/passes/shader_info_collection_pass.cpp','ir/passes/shared_memory_to_storage_pass.cpp','ir/passes/lower_user_clip_planes.cpp','backend/spirv/emit_spirv_context_get_set.cpp','backend/spirv/emit_spirv_image.cpp','backend/spirv/emit_spirv_instructions.h','backend/spirv/spirv_emit_context.cpp','info.h','ir/basic_block.cpp']
rows=[]
for short in paths:
 path='shader_recompiler/'+short;blobs=[git(L,'show',B+':renderer/base133/base/'+path),git(U,'show',UP+'^:src/'+path),git(U,'show',UP+':src/'+path)]
 for name,data in zip(['local','parent','upstream'],blobs):(W/name).write_bytes(data)
 p=subprocess.run(['git','merge-file','-p',str(W/'local'),str(W/'parent'),str(W/'upstream')],capture_output=True,cwd=str(W));assert p.returncode>=0
 d=(C if p.returncode==0 else O/'merge-conflicts')/path;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(p.stdout);rows.append(dict(path=path,clean=p.returncode==0,sha256=hashlib.sha256(p.stdout).hexdigest()));print(path,'clean' if p.returncode==0 else 'CONFLICT')
(O/'consumer-merges.json').write_text(json.dumps(rows,indent=2))
