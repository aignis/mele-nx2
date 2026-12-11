"""Preserve exact upstream scope and the discovered empty-range contract failure."""
import hashlib,json,pathlib,subprocess
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2162-mapped-ranges');M=pathlib.Path('metadata/t2162');M.mkdir(parents=True,exist_ok=True)
upstream='676ea577a6b4c783d1543991050b37ef86a75609'
git=['wsl','-d','Ubuntu','--','git','-C','/home/icasula/e3-t5-f952-20261123/upstream']
patch=subprocess.check_output([*git,'show','--format=fuller',upstream,'--','src/video_core/renderer_vulkan/vk_rasterizer.h'])
(O/'upstream.patch').write_bytes(patch)
header=subprocess.check_output([*git,'show',upstream+':src/video_core/renderer_vulkan/vk_rasterizer.h'],text=True)
gp='renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
def method(s):
    a=s.index('    void ForEachMappedRangeInRange(');b=s.index('\n    }',a)+6
    return s[a:b]
assert method(header)==method(pathlib.Path(gp).read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
recipe=json.loads((O/'recipe.json').read_text())
result=dict(task='T2162',status='BLOCKED_EQUIVALENCE_ZERO_SIZE',ready=False,integrable=False,upstream=upstream,upstream_patch_sha256=sha(O/'upstream.patch'),exact_upstream_method=True,source_commit=recipe['source_commit'],base_commit=recipe['base_commit'],positive_domain=json.loads((O/'bank-nonempty/bank.json').read_text()),negative_log_sha256=sha(O/'bank/run.log'),negative='Size zero: original intersection has no callbacks; candidate equal_range asserts in Boost ICL non_empty::exclusive_less.',consumer_count=len(recipe['units']),switch_compilation='Not run: blocked by equivalence bank gate.',limits=['Exact #5796 delta only.', 'No local callers found to establish a nonzero-size precondition.', 'No GPU/readback/Switch2 validation or performance attribution.', '#5219 and #5277 remain partial/pending; no expansion.'])
(O/'partial.json').write_text(json.dumps(result,indent=2));(M/'partial.json').write_text(json.dumps(result,indent=2));print(result['status'])
