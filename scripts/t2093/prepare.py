"""Freeze committed sources and discover every inherited effective header consumer."""
import io,json,pathlib,subprocess,tarfile
R=pathlib.Path.cwd();O=pathlib.Path('V:/masseffect/me1-sw2/out/t2093-f2-dirty-ranges');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();base='13cfdc03cbdf06317dc058e309d22104c0e6f8f0'
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','renderer/switch_videocore/tests/dirty_scanner_regressions.cpp','renderer/switch_videocore/tests/dirty_scanner_ranges.inc','scripts/t2093','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(O/'source',filter='data')
plan=json.loads(pathlib.Path('V:/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text())
scan="from pathlib import Path; import json; plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text()); units=[u['unit'] for u in plan['units'] if u['group']=='renderer']; p=Path('/tmp/me1-build/t1958/final-renderer'); missing=[n for n in units if not (p/(n+'.d')).exists()]; assert not missing,missing; print(json.dumps([n for n in units if 'renderer/base133/layers/01/t8_dirty_scanner.h' in (p/(n+'.d')).read_text()]))"
consumers=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',scan],text=True));assert len(consumers)>=3,consumers
units=[u for u in plan['units'] if u['unit'] in consumers]
for u in units:
 u['command']=[a.replace('/tmp/me1-build/t1958/final-src/renderer/base133','/mnt/v/masseffect/me1-sw2/out/t2093-f2-dirty-ranges/source/renderer/base133').replace('/tmp/me1-build/t1958/final-renderer','/tmp/me1-build/t2093/objects') for a in u['command']]
 u['cwd']='/tmp/me1-build/t2093'
recipe=dict(task='T2093',base_commit=base,source_commit=commit,source_repo='/mnt/v/masseffect/me1-sw2',units=units,consumer_depfiles=consumers,consumer_scan=dict(renderer_depfiles=187,missing=[]),constraints=['No NRO, link, FTP or Thor.','Production delta limited to effective dirty-scanner header.','Rebuild overlapping objects after integration if any compiled dependency differs.'])
(O/'recipe.json').write_text(json.dumps(recipe,indent=2));print(commit,consumers)
