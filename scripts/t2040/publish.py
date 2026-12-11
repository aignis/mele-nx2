"""Verify published targeted outputs and preserve a compact E2 composition receipt."""
import pathlib,json,hashlib,subprocess,shutil,datetime
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2040-f2-first-page');M=pathlib.Path('metadata/t2040');M.mkdir(parents=True,exist_ok=True)
local=lambda p:pathlib.Path(str(p).replace('/mnt/v/','V:/'))
sha=lambda p:hashlib.sha256(local(p).read_bytes()).hexdigest()
recipe=json.loads((O/'recipe.json').read_text());obj=json.loads((O/'objects.json').read_text());bank=json.loads((O/'bank/bank.json').read_text())
# The first bank receipt had a constant count; the executed C++ log is authoritative.
bank['queries']=int((O/'bank/run.log').read_text().split()[0]);assert bank['queries']==153660 and bank['status']=='PASS';(O/'bank/bank.json').write_text(json.dumps(bank,indent=2))
assert len(obj['objects'])==len(recipe['consumer_depfiles'])==6
for row in obj['objects']:
 assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256']
 rec=json.loads(local(row['receipt']).read_text());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
 deps=json.loads((O/(row['member']+'.dependencies.json')).read_text());assert any('source/header-overlay/video_core/texture_cache/texture_cache.h' in p for p in deps)
 assert any(x['git_path']=='renderer/base133/base/video_core/texture_cache/texture_cache.h' for x in rec['headers'])
base=recipe['base_commit'];source=recipe['source_commit']
for p in ['renderer/base133/layers/01/buffer_cache.cpp','renderer/base133/base/video_core/texture_cache/image.h']:
 assert subprocess.check_output(['git','show',base+':'+p])==subprocess.check_output(['git','show',source+':'+p])
coverage_script="from pathlib import Path; import json; p=Path('/tmp/me1-build/t1958/final-renderer'); plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text()); units=[u['unit'] for u in plan['units'] if u['group']=='renderer']; print(json.dumps(dict(units=len(units),missing=[u for u in units if not (p/(u+'.d')).exists()])))"
coverage=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',coverage_script],text=True));assert coverage==dict(units=187,missing=[])
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2040-f2-first-page'],text=True).strip();assert subprocess.run(['git','merge-base','--is-ancestor',source,'HEAD']).returncode==0
v=dict(task='T2040',status='PASS_TARGETED_DIFFERENTIAL_AND_SWITCH_OBJECTS',base_commit=base,source_commit=source,upstream='shadPS4#5240/145932bf5',reused_recipe='T2006',objects=obj['objects'],bank=bank,consumer_scan=coverage,remote=remote,nro=False,physical=False,limits=['No global PASS; targeted objects only.','Six consumer object replacements are valid only against the recorded source/dependency hashes.','After integration of 2.1/2.2, rebuild overlapping consumers from combined sources; do not overwrite their objects with independent T2040 objects.','No GC, locks, registration, buffer copy/readback or #5219 change.'],disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,vhdx_bytes=pathlib.Path('C:/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx').stat().st_size,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True).strip()))
(O/'verification.json').write_text(json.dumps(v,indent=2))
compose=dict(task='T2040',ready=True,branch='entrega/t2040-f2-first-page',base_commit=base,source_commit=source,delta=['renderer/base133/base/video_core/texture_cache/texture_cache.h','renderer/base133/layers/01/texture_cache.cpp'],verification='out/t2040-f2-first-page/verification.json',objects=obj['objects'],constraints=v['limits'])
(O/'compose-recipe.json').write_text(json.dumps(compose,indent=2))
for name in ['verification.json','recipe.json','objects.json','compose-recipe.json','bank/bank.json']+[pathlib.Path(r['receipt']).name for r in obj['objects']]:shutil.copy2(O/name,M/pathlib.Path(name).name)
index={str(p.relative_to(O)):sha(p) for p in O.glob('*.json')};(M/'evidence-index.json').write_text(json.dumps(index,indent=2))
print(json.dumps(dict(status=v['status'],objects=len(obj['objects']),queries=bank['queries'],disk=v['disk'])))
