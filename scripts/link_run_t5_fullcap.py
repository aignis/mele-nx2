from pathlib import Path
import subprocess,json,shlex,hashlib
root=Path.home()/'e3-t5-f952-20261123';build=root/'build';out=root/'fullcap-link-v1';out.mkdir(exist_ok=False)
assert json.loads((root/'build-result-v3.json').read_text())[-1]['exit']==0
lines=subprocess.check_output(['ninja','-C',str(build),'-t','commands','shadps4'],text=True).splitlines()
link=next(l for l in reversed(lines) if ' -o shadps4 ' in l)
(out/'original-link-command.log').write_text(link)
tokens=shlex.split(link);begin=next(i for i,t in enumerate(tokens) if t.endswith('/clang++-19'));end=tokens.index('&&',begin) if '&&' in tokens[begin:] else len(tokens)
cmd=tokens[begin:end]
old='CMakeFiles/shadps4.dir/src/main.cpp.o';assert cmd.count(old)==1
cmd[cmd.index(old)]=str(root/'adapter-tu-v2/t5_fullcap.o');cmd[cmd.index('-o')+1]=str(root/'t5_fullcap')
with (out/'link.log').open('w') as log:r=subprocess.run(cmd,cwd=build,stdout=log,stderr=subprocess.STDOUT)
(out/'result.json').write_text(json.dumps(dict(command=cmd,cwd=str(build),exit=r.returncode,scope='same pristine f952/clang19/libc++19 build; replace only main object; no mixed historical objects'),indent=2))
print('link',r.returncode,flush=True)
if r.returncode:raise SystemExit(r.returncode)
(out/'binary-sha256.txt').write_text(hashlib.sha256((root/'t5_fullcap').read_bytes()).hexdigest())
cmd=[str(root/'t5_fullcap'),str(root/'capture/manifest.json'),'/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/eboot.bin']
with (out/'run.stdout.log').open('w') as stdout,(out/'run.stderr.log').open('w') as stderr:
 r=subprocess.run(cmd,cwd=root,stdout=stdout,stderr=stderr,timeout=30)
(out/'run-result.json').write_text(json.dumps(dict(command=cmd,exit=r.returncode,upstream_metadata_api_applied=False),indent=2));print('run',r.returncode,flush=True)
