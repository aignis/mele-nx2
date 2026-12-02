from pathlib import Path
import json,hashlib,shutil
N=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201');s=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_125.s');ls=s.read_text().splitlines();i=next(i for i,l in enumerate(ls) if 'tbz x7, #4, L_tso_ok_157' in l)
print('\n'.join(ls[i-6:i+14]));v=json.loads((N/'arm64-dead-nzcv-bank/verification.json').read_text());o=v['off'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in [s,Path(o['command'][0]),Path(o['command'][-1]),s.with_suffix('.o')]: print(str(p),p.exists(),sha(p) if p.exists() else None)
b=json.loads((N/'tso-fallthrough-bank/verification.json').read_text());print('bank keys',list(b));print('remap keys',list(json.loads((N/'tso-fallthrough-entry-fault-contract/remap-obligations.json').read_text())));print('free',{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
