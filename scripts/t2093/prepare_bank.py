"""Freeze a later test-only refinement without changing the source tree of an active object build."""
import io,json,pathlib,subprocess,tarfile
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2093-f2-dirty-ranges');P=O/'final-bank-input';P.mkdir(exist_ok=True)
recipe=json.loads((O/'recipe.json').read_text());commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert subprocess.check_output(['git','show',commit+':renderer/base133/layers/01/t8_dirty_scanner.h'])==subprocess.check_output(['git','show',recipe['source_commit']+':renderer/base133/layers/01/t8_dirty_scanner.h'])
data=subprocess.check_output(['git','-c','core.autocrlf=false','archive',commit,'renderer/base133','renderer/switch_videocore/tests/dirty_scanner_regressions.cpp','renderer/switch_videocore/tests/dirty_scanner_ranges.inc','scripts/t2093'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(P/'source',filter='data')
recipe['object_source_commit']=recipe['source_commit'];recipe['source_commit']=commit
(P/'recipe.json').write_text(json.dumps(recipe,indent=2));print(commit)
