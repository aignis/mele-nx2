"""Fetch pristine f952 and Linux submodules in ext4; never edit upstream sources."""
from pathlib import Path
import subprocess,json
root=Path.home()/'e3-t5-f952-20261123';root.mkdir(exist_ok=True)
source=root/'upstream'
if source.exists():
    raise SystemExit('Preserved checkout already exists; inspect logs before incremental continuation')
commands=[['git','clone','--no-checkout','https://github.com/shadps4-emu/shadPS4.git',str(source)],['git','-C',str(source),'config','core.autocrlf','false'],['git','-C',str(source),'checkout','--detach','f952ac205b8b31f52e47c37a15e0b22b9558f2aa']]
steps=[]
def run(cmd,n):
    with (root/f'bootstrap-clean-{n}.log').open('w') as log:
        r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
    steps.append(dict(command=cmd,exit=r.returncode))
    (root/'bootstrap-clean-result.json').write_text(json.dumps(steps,indent=2))
    if r.returncode:raise SystemExit(r.returncode)
for n,cmd in enumerate(commands):run(cmd,n)
paths=subprocess.check_output(['git','-C',str(source),'config','--file','.gitmodules','--get-regexp','path'],text=True)
paths=[l.split(None,1)[1] for l in paths.splitlines() if not l.endswith(('externals/mesa-kosmickrisp','externals/vulkan-loader'))]
run(['git','-C',str(source),'submodule','update','--init','--recursive','--jobs','8','--',*paths],3)
