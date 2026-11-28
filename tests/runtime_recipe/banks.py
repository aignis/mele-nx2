from pathlib import Path
import subprocess,json,sys
r=Path(__file__).resolve().parents[2];n='77' if 't77b' in str(r) else '80';t='t823' if n=='77' else 't80';o=r/'out/recipe-tests';o.mkdir(parents=True,exist_ok=True)
commands=[[sys.executable,str(r/'tests/runtime_recipe/startup.py')]]
for script in ['run_context.py','run_boundaries.py']+(['run_indirect.py'] if n=='77' else ['qemu.py']):commands.append([sys.executable,str(r/'tests'/t/script)])
commands.append([sys.executable,str(r/'tests'/t/'run_hle.py'),str(o/'hle'),str(r/'out/codex-imports/final')])
commands.append([sys.executable,str(r/'tests/t80/indirect.py'),'--out',str(o/'indirect')])
for i,cmd in enumerate(commands):
 with (o/f'bank-{i}.log').open('w') as log:x=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 assert x.returncode==0,str(o/f'bank-{i}.log')
 print(n,i,'PASS',flush=True)
(o/'banks.json').write_text(json.dumps(commands,indent=2))
