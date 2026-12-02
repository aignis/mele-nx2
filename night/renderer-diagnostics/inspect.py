import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');g=R/'out/124-terminal-fixed/candidate-inputs/gpu'
for p in [g/'receipt.json',g/'verification.json',R/'out/133-savedata-names-prepared/receipt.json']:
 j=json.loads(p.read_text());print(p.name,str(j)[:200] if '133-' in str(p) else [(k,str(v)[:450]) for k,v in j.items() if k!='objects'])
for p in [g/'source/buffer.cpp',R/'out/124-terminal-gpu-fixed/source/buffer.cpp']:
 print(p,hashlib.sha256(p.read_bytes()).hexdigest());print('\n'.join(l for l in p.read_text().splitlines() if any(k in l for k in ['vmaCreateBuffer','reserve','reserve_minus2','result ==','VK_ERROR_OUT'])))
