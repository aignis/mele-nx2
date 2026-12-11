"""Preserve compact receipts in Git; keep binary artifacts only in out/."""
import datetime, hashlib, json, pathlib, shutil, subprocess
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2003-f2-diagnostics'); M=pathlib.Path('metadata/t2003');M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
v=json.loads((O/'verification.json').read_text()); assert v['status']=='PASS_TARGETED_BANK_AND_SWITCH_OBJECTS'
recipe=json.loads((O/'recipe.json').read_text())
base=subprocess.check_output(['git','show',recipe['base_commit']+':renderer/base133/layers/01/vk_rasterizer.cpp'])
historical=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/final-unit-results.json').read_text())
old=next(u for u in historical['units'] if u.get('member')=='src__video_core__renderer_vulkan__vk_rasterizer.cpp.o')
v['historical_rasterizer_metadata']=dict(canonical_blob_sha256=hashlib.sha256(base).hexdigest(),historical_source_sha256_before=old['source_sha256_before'],historical_source_sha256_inconsistent=old['source_sha256'],policy='Use canonical commit blob; do not inherit inconsistent historical source_sha256.')
v['compile_remote']=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2003-f2-diagnostics'],text=True).strip()
assert recipe['source_commit'] in v['compile_remote']
v['disk']=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,vhdx_bytes=pathlib.Path('C:/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx').stat().st_size,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True).strip())
(O/'verification.json').write_text(json.dumps(v,indent=2))
files=['recipe.json','objects.json','verification.json','bank/bank.json']+[pathlib.Path(x['receipt']).name for x in v['objects']]
for name in files:shutil.copy2(O/name,M/pathlib.Path(name).name)
index={str(p.relative_to(O)):sha(p) for p in O.glob('*.json')}
(M/'evidence-index.json').write_text(json.dumps(index,indent=2))
print(json.dumps(dict(status=v['status'],objects=len(v['objects']),base=recipe['base_commit'],source=recipe['source_commit'],disk=v['disk'])))
