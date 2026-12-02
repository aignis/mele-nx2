"""Verify exact T2154 rollback and scoped reusable evidence; no F2 acceptance claim."""
import pathlib,json,hashlib,subprocess,shutil,datetime
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2174-id-buckets');M=pathlib.Path('metadata/t2174');M.mkdir(parents=True,exist_ok=True)
local=lambda p:pathlib.Path(str(p).replace('/mnt/v/','V:/'))
sha=lambda p:hashlib.sha256(local(p).read_bytes()).hexdigest()
r=json.loads((O/'recipe.json').read_text());o=json.loads((O/'objects.json').read_text())
paths=['renderer/base133/base/video_core/texture_cache/texture_cache.h','renderer/base133/layers/01/texture_cache.cpp']
git=lambda *a:subprocess.check_output(['git',*a])
for p in paths:assert git('show',r['source_commit']+':'+p)==git('show','bdd0f4f7:'+p)
base=git('rev-parse',r['source_commit']+'^').decode().strip()
assert sorted(git('diff','--name-only',base,r['source_commit'],'--','renderer').decode().splitlines())==sorted(paths)
original=git('diff','bdd0f4f7','095e35b9','--','renderer')
rollback=git('diff',r['source_commit'],base,'--','renderer')
assert original==rollback,'Production rollback differs from original BucketEntry delta'
banks={n:json.loads((O/n/'bank.json').read_text()) for n in ['bank','registration-switch','registration-linux']}
assert banks['bank']['status']=='PASS' and banks['bank']['queries']==153660
assert all(banks[n]['status']=='PASS_ID_BUCKETS' for n in ['registration-switch','registration-linux'])
assert len(o['objects'])==len(r['units'])==6
for x in o['objects']:
 assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
 receipt=json.loads(local(x['receipt']).read_text())
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in receipt['sources']+receipt['headers'])
 deps=json.loads((O/(x['member']+'.dependencies.json')).read_text())
 assert any('source/header-overlay/video_core/texture_cache/texture_cache.h' in p for p in deps)
v=dict(task='T2174',ready=True,status='PASS_SCOPED_EQUIVALENCE_AND_SIX_SWITCH_CONSUMERS',base_commit=base,source_commit=r['source_commit'],branch='entrega/t2174-id-buckets',delta=paths,exact_reverse_T2154=True,exact_T2149_productive_blobs=True,banks=banks,objects=o['objects'],preserved_comparison='out/t2154-bucket-entry/verification.json',limits=['Candidate only; no comparable CPU/memory measurement or accepted optimization.', 'No NRO, link, FTP or physical validation.', 'F2 remaining scope unchanged; no expansion of #5219.', 'ID buckets intentionally restore rejected/duplicate image slot reads; six in directed registration fixture.', 'Six affected Switch consumers rebuilt; overlapping objects must be rebuilt from integrated sources before linking.'],disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free))
(O/'verification.json').write_text(json.dumps(v,indent=2))
for n in ['recipe.json','objects.json','verification.json']:shutil.copy2(O/n,M/n)
for n,b in banks.items():(M/(n+'.json')).write_text(json.dumps(b,indent=2))
print(v['status'])
