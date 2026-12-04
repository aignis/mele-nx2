"""The known physical T3138 capture must remain ineligible."""
import importlib.util
import json
from pathlib import Path
p=Path(__file__).parents[1]/'t3088/analyze.py'
s=importlib.util.spec_from_file_location('legacy',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
root=Path('/mnt/v/masseffect/me1-sw2')
run=root/'out/t3138/collection/T3103/e57d2b49311cbb5aaa5ff791ed3bed73/c3c114ea1399d82df1d8b70ac0f4d38c'
out=root/'out/t3152'
try:r=m.recorded(dict(run_dir=str(run)),out,'physical-t3138')
except (ValueError,AssertionError,KeyError,OSError,TypeError) as e:r=dict(eligible=False,reasons=[str(e)])
assert not r['eligible'], 'Physical T3138 must not become eligible'
assert 'missing/invalid recorded present bridge' in ';'.join(r['reasons']),r
(out/'physical-t3138-rejected.json').write_text(json.dumps(r,indent=2)+'\n')
print('PASS physical T3138 remains rejected:',r['reasons'])
