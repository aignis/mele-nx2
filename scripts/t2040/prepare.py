"""Freeze committed sources and inherited F0 compiler recipes; run in Windows."""
import io, json, pathlib, subprocess, tarfile, hashlib
R=pathlib.Path.cwd(); O=pathlib.Path('V:/masseffect/me1-sw2/out/t2040-f2-first-page')
O.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','scripts/t2040','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(O/'source',filter='data')
overlay=O/'source/header-overlay/video_core/texture_cache/texture_cache.h';overlay.parent.mkdir(parents=True,exist_ok=True)
overlay.write_bytes((O/'source/renderer/base133/base/video_core/texture_cache/texture_cache.h').read_bytes())
plan=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text())
# Discover all real consumers using the original compiler depfiles, including transitive includes.
scan="from pathlib import Path; import json; print(json.dumps([p.name[:-2] for p in Path('/tmp/me1-build/t1958/final-renderer').glob('*.d') if 'video_core/texture_cache/texture_cache.h' in p.read_text()]))"
consumers=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',scan],text=True))
units=[u for u in plan['units'] if u['unit'] in consumers]
assert len(units)==len(consumers) and len(units)>=3, consumers
for u in units:
 u['command']=[a.replace('/tmp/me1-build/t1958/final-src/renderer/base133','/mnt/v/masseffect/me1-sw2/out/t2040-f2-first-page/source/renderer/base133').replace('/tmp/me1-build/t1958/final-renderer','/tmp/me1-build/t2040/objects') for a in u['command']]
 u['command'].insert(1,'-I/mnt/v/masseffect/me1-sw2/out/t2040-f2-first-page/source/header-overlay')
 u['cwd']='/tmp/me1-build/t2040'
recipe=dict(task='T2040',base_commit=subprocess.check_output(['git','merge-base','HEAD','integration/me1'],text=True).strip(),source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',units=units,reused_research='T2006',upstream='shadPS4#5240/145932bf5',consumer_depfiles=consumers,limits=['Targeted objects only; no NRO, link, FTP or physical validation.','External compiler dependencies inherited from F0, hashed before/after; not a hermetic rebuild.'])
(O/'recipe.json').write_text(json.dumps(recipe,indent=2))
print(commit)
