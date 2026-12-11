"""Freeze committed sources and inherited F0 compiler recipes; run in Windows."""
import io, json, pathlib, subprocess, tarfile, hashlib
R=pathlib.Path.cwd(); O=pathlib.Path('V:/masseffect/me1-sw2/out/t2003-f2-diagnostics')
O.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2003','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(O/'source',filter='data')
plan=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text())
units=[u for u in plan['units'] if any(n in u['unit'] for n in ['vk_rasterizer.cpp','vk_pipeline_cache.cpp','vk_scheduler.cpp'])]
assert len(units)==3
for u in units:
 u['command']=[a.replace('/tmp/me1-build/t1958/final-src/renderer/base133','/mnt/v/masseffect/me1-sw2/out/t2003-f2-diagnostics/source/renderer/base133').replace('/tmp/me1-build/t1958/final-renderer','/tmp/me1-build/t2003/objects') for a in u['command']]
 if 'vk_rasterizer' in u['unit']:
  index=u['command'].index('-I/home/icasula/e2-t72-all-in-one/out/t72/library/tree');u['command'].insert(index,'-I/mnt/v/masseffect/me1-sw2/out/t2003-f2-diagnostics/source/renderer/base133/base')
 u['cwd']='/tmp/me1-build/t2003'
recipe=dict(task='T2003',base_commit=subprocess.check_output(['git','merge-base','HEAD','integration/me1'],text=True).strip(),source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',units=units,reused_research='T1979',preserved_lab_commit='1a16e5151db99aa20577f505c5f8d65939597aef',limits=['Targeted objects only; no NRO, link, FTP or physical validation.','External compiler dependencies inherited from F0, hashed before/after; not a hermetic rebuild.'])
(O/'recipe.json').write_text(json.dumps(recipe,indent=2))
print(commit)
