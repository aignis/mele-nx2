"""Synthetic prefix rejection cases; independent of pending T3150 wire schema."""
import copy
import json
from pathlib import Path
from prefix import interval

a=dict(generation=7, present=40, loss=0, valid=True)
b=dict(a, present=43)
retained={(7,i) for i in range(1,44)}
assert interval(a,b,3,retained)==[41,42,43]
cases=[]
for label, field, value in [('generation','generation',8),('loss','loss',1),('ID jump','present',44),('invalid boundary','valid',False)]:
    bad=dict(b);bad[field]=value
    try:interval(a,bad,3,retained)
    except ValueError as e:cases.append(dict(case=label,reason=str(e)))
    else:raise AssertionError(label)
for label, rows in [('missing ID',retained-{(7,42)}),('wrong generation', {(8,i) for i in range(1,44)})]:
    try:interval(a,b,3,rows)
    except ValueError as e:cases.append(dict(case=label,reason=str(e)))
    else:raise AssertionError(label)
out=Path('/mnt/v/masseffect/me1-sw2/out/t3152');out.mkdir(exist_ok=True)
(out/'prefix-tests.json').write_text(json.dumps(dict(synthetic=True,pass_all=True,cases=cases),indent=2)+'\n')
print('PASS six synthetic rejection cases and contiguous prefix')
