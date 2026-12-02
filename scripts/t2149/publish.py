"""Verify targeted outputs and preserve T2149 evidence for integration."""
import datetime, hashlib, json, pathlib, shutil, subprocess
O = pathlib.Path('V:/masseffect/me1-sw2/out/t2149-5219-walk')
M = pathlib.Path('metadata/t2149'); M.mkdir(parents=True, exist_ok=True)
local = lambda p: pathlib.Path(str(p).replace('/mnt/v/', 'V:/'))
sha = lambda p: hashlib.sha256(local(p).read_bytes()).hexdigest()
recipe = json.loads((O/'recipe.json').read_text())
objects = json.loads((O/'objects.json').read_text())
bank = json.loads((O/'bank/bank.json').read_text())
assert bank['status'] == 'PASS' and bank['queries'] == 153660
assert len(objects['objects']) == len(recipe['consumer_depfiles']) == 6
partial = json.loads((M/'partial.json').read_text())
for saved in partial['objects']:
    row = next(r for r in objects['objects'] if r['member']==saved['member'])
    assert row['sha256']==saved['sha256'] and row['receipt_sha256']==saved['receipt_sha256']
for row in objects['objects']:
    assert sha(row['path']) == row['sha256']
    assert sha(row['receipt']) == row['receipt_sha256']
    receipt = json.loads(local(row['receipt']).read_text())
    assert all(x['git_blob_sha256'] == x['sha256_before'] == x['sha256_after'] for x in receipt['sources'] + receipt['headers'])
    deps = json.loads((O/(row['member']+'.dependencies.json')).read_text())
    assert any('source/header-overlay/video_core/texture_cache/texture_cache.h' in p for p in deps)
    if 'vk_rasterizer' in row['member']:
        hashes = [h for p,h in deps.items() if p.endswith('/renderer_object_diagnostics.h')]
        assert len(hashes)==1 and hashes[0].startswith('b3e0d5ec')
base = recipe['base_commit']; source = recipe['source_commit']
for p in ['renderer/base133/layers/01/texture_cache.cpp', 'renderer/base133/base/video_core/texture_cache/image.h', 'renderer/base133/layers/01/buffer_cache.cpp']:
    assert subprocess.check_output(['git', 'show', base+':'+p]) == subprocess.check_output(['git', 'show', source+':'+p])
remote = subprocess.check_output(['git', 'ls-remote', 'origin', 'refs/heads/entrega/t2149-5219-walk'], text=True).split()[0]
assert remote == subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
v = dict(task='T2149', status='PASS_TARGETED_BANK_AND_SWITCH_OBJECTS', base_commit=base, source_commit=source, remote=remote, bank=bank, objects=objects['objects'], upstream='8e23388af83fe31ec6372a29e3940e2b459dfc6d', prerequisite='T2148: seven callbacks preserve address, size and registration', changes=['stateless first intersecting page rule', 'fix existing ForEachPage invoke_result_t early-stop detection'], limits=['Separable traversal block only; does not complete #5219 or F2.', 'Six targeted objects; no global build PASS, NRO or graphics validation.', 'Rebuild overlapping consumers from integrated sources before linking.', 'Nested traversal independence intentionally differs from historical Picked exclusion.'], disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), C_free=shutil.disk_usage('C:/').free, V_free=shutil.disk_usage('V:/').free, wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True)))
(O/'verification.json').write_text(json.dumps(v, indent=2))
v['ready'] = True
v['supersedes'] = 'metadata/t2149/partial.json'
(O/'verification.json').write_text(json.dumps(v, indent=2))
for name in ['verification.json', 'recipe.json', 'resume-recipe.json', 'objects.json', 'bank/bank.json']:
    shutil.copy2(O/name, M/pathlib.Path(name).name)
print(v['status'], len(objects['objects']), bank['queries'])
