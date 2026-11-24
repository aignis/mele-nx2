from pathlib import Path
import argparse,json,subprocess,shutil,os
ap=argparse.ArgumentParser(description='Rebuild only the experimental normal bank in a fresh WSL ext4 directory')
ap.add_argument('--base',type=Path,default=Path('/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530'))
ap.add_argument('--project',type=Path,default=Path('/mnt/v/masseffect/me1-sw2/out/wt-movie-direct'))
ap.add_argument('--validation-root',type=Path,default=Path('/home/icasula/e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer'))
ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--run',action='store_true')
a=ap.parse_args();source=Path(__file__).resolve().parent;out=a.out.expanduser().resolve()
if not out.is_relative_to(Path.home().resolve()):raise SystemExit('Build output must be under WSL home/ext4')
out.mkdir(exist_ok=False)
shutil.copytree(a.base/'renderer',out/'renderer')
shutil.copytree(a.project/'renderer/replay/shadps4',out/'renderer/replay/shadps4',dirs_exist_ok=True)
subprocess.run(['git','apply',str(source/'bankfix.patch')],cwd=out,check=True)
original_bank='/home/icasula/e3-bink-diag-20261124/bankfix-20261124-0556'
original_base='/home/icasula/e3-bink-diag-20261124/ablation-20261124-0530'
for name in ['bank_control.cpp','run_final.py','verify_results.py']:
 text=(source/name).read_text().replace(original_base,str(a.base.resolve()));(out/name).write_text(text)
os.symlink(a.validation_root.resolve(),out/'validation-layer',target_is_directory=True)
def rewritten(cmd):return [t.replace(original_bank,str(out)).replace(original_base,str(a.base.resolve())) for t in cmd]
commands=[json.loads((source/'compile-command-v3.json').read_text()),*json.loads((source/'detiler-commands-final.json').read_text()),json.loads((source/'link-command-v3.json').read_text())]
for i,cmd in enumerate(commands):
 with (out/f'rebuild-{i}.log').open('w') as log:subprocess.run(rewritten(cmd),cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True)
if a.run:
 subprocess.run(['python3',str(out/'run_final.py')],cwd=out,check=True)
 subprocess.run(['python3',str(out/'verify_results.py')],cwd=out,check=True)
print(out)
