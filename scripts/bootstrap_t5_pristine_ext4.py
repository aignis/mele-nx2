from pathlib import Path
import subprocess,json
root=Path.home()/'e3-t5-f952-20261123';source=root/'upstream'
commands=[['git','clone','--no-checkout','https://github.com/shadps4-emu/shadPS4.git',str(source)],['git','-C',str(source),'config','core.autocrlf','false'],['git','-C',str(source),'checkout','--detach','f952ac205b8b31f52e47c37a15e0b22b9558f2aa'],['git','-C',str(source),'submodule','update','--init','--recursive','--jobs','8']]
steps=[]
for n,cmd in enumerate(commands):
 with (root/f'clean-bootstrap-{n}.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 steps.append(dict(command=cmd,exit=r.returncode));(root/'clean-bootstrap-result.json').write_text(json.dumps(steps,indent=2))
 print(n,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
