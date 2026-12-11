"""Preserve partial compiler evidence without claiming six-consumer approval."""
import hashlib, json, pathlib
o = pathlib.Path('V:/masseffect/me1-sw2/out/t2149-5219-walk')
m = pathlib.Path('metadata/t2149'); m.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
recipe = json.loads((o/'recipe.json').read_text())
objects = []
for u in recipe['units']:
    p = o/u['unit']; r = o/(u['unit']+'.receipt.json')
    if not p.exists() or not r.exists(): continue
    rec = json.loads(r.read_text())
    assert all(x['git_blob_sha256'] == x['sha256_before'] == x['sha256_after'] for x in rec['sources']+rec['headers'])
    objects.append(dict(member=u['unit'], sha256=sha(p), receipt_sha256=sha(r)))
v = dict(task='T2149', status='PARTIAL_SWITCH_RECIPE_BLOCKED', ready=False, base_commit=recipe['base_commit'], source_commit=recipe['source_commit'], bank=json.loads((o/'bank/bank.json').read_text()), objects=objects, failure='Inherited compiler recipe misses video_core/renderer_vulkan/renderer_object_diagnostics.h for vk_rasterizer; request coherent recipe after two header-coherence failures.', limits=['Three of six consumers compiled; no complete Switch PASS.', 'No NRO or graphics validation.', 'GC, scanner, locks, registration unchanged.', 'ForEachPage preexisting bool return-type detection fixed; early-stop is tested against contract, not old broken behavior.'])
(m/'partial.json').write_text(json.dumps(v, indent=2))
print(v['status'], len(objects), v['bank']['queries'])
