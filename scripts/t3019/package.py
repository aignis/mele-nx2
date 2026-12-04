"""Reuse the fork T2905 guarded-libgcc pass and the original NRO packaging flags."""
from pathlib import Path
import argparse,hashlib,json,shlex,subprocess
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();b=a.output/'bin';commands=[]
def run(cmd):
 commands.append(list(map(str,cmd)));subprocess.run(list(map(str,cmd)),check=True)
helper=a.repo/'tools/t2905/patch_replay_libgcc.py';blob=subprocess.check_output(['git','-C',str(a.repo),'show','36da2d50:tools/t2905/patch_replay_libgcc.py']);assert helper.read_bytes()==blob
run(['python3',helper,b/'masseffect',b/'masseffect.compat.elf'])
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-strip','-o',b/'masseffect.compat.stripped.elf',b/'masseffect.compat.elf'])
tokens=shlex.split((a.output/'ru-commands.txt').read_text().splitlines()[-1]);i=next(i for i,s in enumerate(tokens) if s.endswith('/elf2nro'));cmd=tokens[i:];cmd[1]=str(b/'masseffect.compat.stripped.elf');cmd[2]=str(b/'masseffect-nx-rus.nro');assert any(s.startswith('--icon=') for s in cmd);run(cmd)
r=dict(task='T3019',commands=commands,helper_commit='36da2d50b1f87aea0d88e16c25155397ad1affb4',helper_sha256=hashlib.sha256(blob).hexdigest(),compatibility='Existing fail-closed T2905 pass: five SME/GCS instructions with verified guards; original ELF unchanged.',artifacts=[dict(path=str(x),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in [b/'masseffect',b/'masseffect.compat.elf',b/'masseffect-nx-rus.nro']]);(a.output/'package-receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
