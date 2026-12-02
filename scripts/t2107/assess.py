"""Pin upstream #4782 and derive its coherent migration boundary without enabling it."""
from pathlib import Path
import subprocess,json,hashlib,re,datetime
UP=Path('/home/icasula/e3-t5-f952-20261123/upstream');LOCAL=Path('/mnt/v/masseffect/me1-sw2');O=Path('/mnt/v/masseffect/me1-sw2/out/t2107-sharp-fetch');O.mkdir(exist_ok=True)
BASE='17feab403969d90aca6a0e206d6b1325fe2f4a70';COMMIT='1cf28cbc96c062a255e25f319026d1eb86721237'
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL)
sha=lambda b:hashlib.sha256(b).hexdigest()
patch=git(UP,'show','--format=email','--find-renames',COMMIT);(O/'upstream.patch').write_bytes(patch)
rows=[]
for section in patch.decode().split('diff --git ')[1:]:
 old,new=section.splitlines()[0].split();name=new[2:]
 if not name.startswith('src/'):continue
 path='renderer/base133/base/'+name[4:]
 try:local=git(LOCAL,'show',BASE+':'+path).decode()
 except subprocess.CalledProcessError:local=''
 try:up=git(UP,'show',COMMIT+':'+name)
 except subprocess.CalledProcessError:continue
 dest=O/'upstream'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(up)
 hunks=[]
 for hunk in re.split(r'(?m)^@@ ',section)[1:]:
  header,body=hunk.split('\n',1);before=[]
  for line in body.splitlines():
   if line.startswith((' ','-')):before.append(line[1:])
   elif line.startswith('+') or line.startswith('\\ No newline'):continue
   else:break
  text='\n'.join(before);hunks.append(dict(header=header,exact_preimage_count=local.count(text) if text else 0))
 rows.append(dict(upstream=name,local=path,local_present=bool(local),upstream_blob=git(UP,'rev-parse',COMMIT+':'+name).decode().strip(),sha256=sha(up),hunks=hunks))
required=['src/shader_recompiler/ir/passes/resource_discover_pass.cpp','src/shader_recompiler/ir/passes/resource_pass.h','src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp','src/shader_recompiler/ir/passes/resource_patching_pass.cpp','src/shader_recompiler/resource.h','src/shader_recompiler/recompiler.cpp']
assert all(any(r['upstream']==name for r in rows) for name in required)
read=lambda path:git(LOCAL,'show',BASE+':renderer/base133/base/'+path).decode()
current_flat=read('shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp');current_runtime=read('shader_recompiler/ir/passes/srt_runtime.h');current_srt=read('shader_recompiler/ir/passes/srt.h');upflat=(O/'upstream/src/shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp').read_text()
ops=re.search(r'enum class SrtOp[^;]+;',current_srt).group();assert ops=='enum class SrtOp : u32 { End, PushPtrUd, PushPtrImm, CopyImm, PopPtr };'
assert 'T8::Mapped(addr,sizeof(T))' in current_runtime and 'SrtSafeRead' in current_runtime
assert 'GenerateX86SrtProgram' in current_flat and 'VisitPortable' in current_flat
assert 'VisitPortable' not in upflat and 'SrtOp::' not in upflat
compute=upflat[upflat.index('static bool ComputeOffset'):upflat.index('static inline void PopPtr')]
required_ops=sorted(set(re.findall(r'case IR::Opcode::(\w+)',compute)))
assert {'ReadConstBuffer','IMul32','BitFieldUExtract','UMax32','BitwiseAnd32'}<=set(required_ops)
# The current tracking pass stores only one source index; a header/constructor-only migration cannot compile.
tracking=read('shader_recompiler/ir/passes/resource_tracking_pass.cpp');assert '.sharp_idx = sharp_idx' in tracking and '.inline_cbuf =' in tracking
representation=(O/'upstream/src/shader_recompiler/resource.h').read_text();assert 'SharpFetch<AmdGpu::Buffer> sharp_fetch' in representation and 'u32 sharp_idx;' not in representation
# Parser compatibility is a separate blob witness, never an inherited task branch.
parser='renderer/base133/base/shader_recompiler/frontend/fetch_shader.h';before=git(LOCAL,'show',BASE+':'+parser).decode();after=git(LOCAL,'show','f09f6a564fba901078b1af163bc1cdd8da52c808:'+parser).decode();assert before.split('    bool operator==')[0]==after.split('    bool operator==')[0]
result=dict(task='T2107',base_commit=BASE,upstream_commit=COMMIT,patch_sha256=sha(patch),status='MINIMUM_COHERENT_CUT_REQUIRES_PORTABLE_SRT_LOWERING',ready=False,production_modified=False,sections=rows,chain=required,portable_ops=ops,upstream_offset_ir_operations=required_ops,blockers=[dict(code='NO_PORTABLE_UPSTREAM_FLATTEN_LOWERING',detail='Upstream GenerateSrtProgram only emits Xbyak code. Replacing the Switch pass removes VisitPortable and mapped SrtSafeRead; retaining it cannot consume the new dynamic-offset and ReadConstBuffer dependency graph.'),dict(code='RESOURCE_ABI_AND_SERIALIZATION_CHANGE',detail='Buffer/image/sampler resources change from sharp_idx/inline descriptors to SharpFetch arrays and post-ops. ResourceTrackingPass, specialization, SPIR-V, Vulkan and raw serialized Info resource lists must migrate together with cache version invalidation.'),dict(code='CONSTRUCTOR_ONLY_REJECTED',detail='SharpReference discovery and flatten source flags are inputs to ConstructSharpFetch. A constructor replacement cannot reconstruct scattered dwords or unknown markers.')],minimum_cut=dict(representation='SharpFetch and null/unknown semantics',producer='ResourceDiscoverPass -> SSA/unstructured lowering -> FlattenExtendedUserdataPass with bounded portable generator',consumer='ResourcePatchingPass + resource readers + SPIR-V/Vulkan + serialized cache version',decision_needed='First adapt upstream Flatten to the existing bounded five-op SRT runtime for immediate offsets, preserving upstream UNKNOWN_LOCATION propagation for unsupported expressions; extending offset evaluation is a separate wider slice.'),parser_t2095=dict(commit='f09f6a564fba901078b1af163bc1cdd8da52c808',field_layout_unchanged=True,history_inherited=False),constraints=['No active source edits or constructor substitution.','No Runtime, BackingPages, #5219, NRO or FTP.'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'assessment.json').write_text(json.dumps(result,indent=2));print(json.dumps(dict(status=result['status'],upstream_files=len(rows),offset_operations=required_ops,ready=False)))
