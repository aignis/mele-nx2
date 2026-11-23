from pathlib import Path
import json,subprocess,shlex
root=Path.home()/'e3-t5-f952-20261123';out=root/'adapter-tu-v10';out.mkdir(exist_ok=False)
adapter=root/'adapter'
original=Path('/mnt/v/masseffect/me1-sw2/out/wt-e3-f952-images')
for rel in ['renderer/offscreen/t5_fullcap.cpp','renderer/replay/capture.h','renderer/replay/pm4_alloc_probe.h','runtime/switch/source/lift_diag.h']:
 dest=adapter/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((original/rel).read_bytes())
db=json.loads((root/'build/compile_commands.json').read_text());e=next(e for e in db if e['file'].endswith('/src/main.cpp'))
cmd=shlex.split(e['command']);cmd[cmd.index('-o')+1]=str(out/'t5_fullcap.o');cmd[cmd.index(e['file'])]=str(adapter/'renderer/offscreen/t5_fullcap.cpp')
r=subprocess.run(cmd,cwd=e['directory'],capture_output=True,text=True);(out/'compile.log').write_text(r.stdout+r.stderr);(out/'result.json').write_text(json.dumps(dict(command=cmd,exit=r.returncode,scope='full capture adapter TU only; no link or GPU execution'),indent=2));print(r.returncode);print((r.stdout+r.stderr)[-5000:])

raise SystemExit(r.returncode)
