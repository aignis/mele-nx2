"""Verify scoped T2154 results and publish reproducible composition evidence."""
import datetime,hashlib,json,pathlib,subprocess,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2154-bucket-entry');M=pathlib.Path('metadata/t2154');M.mkdir(parents=True,exist_ok=True)
local=lambda p:pathlib.Path(str(p).replace('/mnt/v/','V:/'))
sha=lambda p:hashlib.sha256(local(p).read_bytes()).hexdigest()
recipe=json.loads((O/'recipe.json').read_text());objects=json.loads((O/'objects.json').read_text())
banks={n:json.loads((O/n/'bank.json').read_text()) for n in ['bank','registration-switch','registration-linux']}
assert all(b['status']=='PASS' for b in banks.values()) and banks['bank']['queries']==153660
assert len(objects['objects'])==len(recipe['units'])==6
for r in objects['objects']:
    assert sha(r['path'])==r['sha256'] and sha(r['receipt'])==r['receipt_sha256']
    receipt=json.loads(local(r['receipt']).read_text())
    assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
    deps=json.loads((O/(r['member']+'.dependencies.json')).read_text())
    assert any('source/header-overlay/video_core/texture_cache/texture_cache.h' in p for p in deps)
    if 'vk_rasterizer' in r['member']:
        h=[v for p,v in deps.items() if p.endswith('/renderer_object_diagnostics.h')]
        assert len(h)==1 and h[0].startswith('b3e0d5ec')
base=recipe['base_commit'];source=recipe['source_commit']
delta=['renderer/base133/base/video_core/texture_cache/texture_cache.h','renderer/base133/layers/01/texture_cache.cpp']
changed=subprocess.check_output(['git','diff','--name-only',base,source,'--','renderer'],text=True).splitlines()
assert sorted(changed)==sorted(delta)
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2154-bucket-entry-final'],text=True).split()[0]
assert remote==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
v=dict(task='T2154',status='PASS_TARGETED_DIFFERENTIAL_REGISTRATION_AND_SWITCH',ready=True,branch='entrega/t2154-bucket-entry-final',base_commit=base,source_commit=source,remote=remote,delta=delta,banks=banks,objects=objects['objects'],constraints=['Full-width BucketEntry only; no compression, LRU or lock change.', 'Switch and Linux registration/unregistration tested as literal source bodies.', 'Six targeted Switch consumers; no complete Linux renderer build or global F2 PASS.', 'No NRO, readback or physical performance validation.', 'Rebuild overlapping objects from integrated sources before linking.'],disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True)))
(O/'verification.json').write_text(json.dumps(v,indent=2))
for name in ['verification.json','recipe.json','objects.json']:
    shutil.copy2(O/name,M/name)
for name,b in banks.items():(M/(name+'.json')).write_text(json.dumps(b,indent=2))
print(v['status'],len(objects['objects']))
