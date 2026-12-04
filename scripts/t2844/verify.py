"""Verify generated consumer receipts; record renderer replay blocker without a global PASS."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2844')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((O/'recipe.json').read_text());d=json.loads((O/'objects.json').read_text())
expected={'backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__renderer_vulkan__vk_shader_hle.cpp.o'}
assert {x['member'] for x in d['objects']}==expected
exact_commit=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','rev-parse',r['source_commit']],text=True).strip()
for x in d['objects']:
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 rec=json.loads(Path(x['receipt']).read_text())
 assert all(v['git_blob_sha256']==v['sha256_before']==v['sha256_after'] for v in rec['sources']+rec['headers'])
 assert rec['compile_returncode']==0
 assert all(v['commit']==exact_commit for v in rec['sources']+rec['headers'])
 assert any(v['git_path'].endswith('vk_rasterizer.h') for v in rec['headers'])
old=Path('/mnt/v/masseffect/me1-sw2/out/t2793/result.json')
t=json.loads(old.read_text());assert t['status']=='HEADER_DECODED_SEMANTIC_REPLAY_REJECTED' and not t['receipt']['backend_executed']
result=dict(task='T2844',status='PASS_FOUR_TARGETED_OBJECTS_FUNCTIONAL_REPLAY_BLOCKED',source_commit=r['source_commit'],base=r['baseline'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),recipe_sha256=sha(O/'recipe.json'),objects=d['objects'],functional_test=dict(status='BLOCKED_NOT_EXECUTED',evidence=str(old),sha256=sha(old),missing=['Physical CP capture b9bfef7e assigned to paused T2794','Queue initial register/CE state; versioned shader/descriptor/buffer/image resources; synchronization and allocation lifetime','Coherent executable R0 Liverpool/Vulkan closure exercising this exact candidate'],excluded=['T2842 storage fixture is not the renderer','T2538 controlled CP replaces ProcessGraphics and cannot validate BindTextures','T2115 historical replay uses another source/renderer closure; no equivalence to aa42b15a']),limits=['No complete renderer PASS','No NRO, integration or performance claim'],disk={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
(O/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'])
