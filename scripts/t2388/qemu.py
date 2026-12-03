"""Rerun unchanged T2371 directed equivalence bank in isolated T2388 paths."""
from pathlib import Path
import shutil,hashlib,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2382-t2388-fp-candidate/bank');O.mkdir(exist_ok=False)
old=Path('/mnt/v/masseffect/me1-sw2/out/t2371-fp-flags');shutil.copyfile(old/'cases.json',O/'cases.json')
for name in ['bank.py','fault.py']:
 p=W/'scripts/t2371'/name
 text=p.read_text().replace('/out/t2371-fp-flags','/out/t2382-t2388-fp-candidate/bank').replace('/tmp/me1-build/t2371-bank','/tmp/me1-build/t2388-bank')
 q=O/name;q.write_text(text);exec(compile(text,str(q),'exec'),dict(__file__=str(q)))
