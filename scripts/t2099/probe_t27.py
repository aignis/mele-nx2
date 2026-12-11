"""Compile the existing T27 probe against F2, without changing either backend."""
import pathlib,json,subprocess,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2099-linux-f2';B=pathlib.Path('/tmp/me1-build/t2099');S=B/'source';d=json.loads((O/'probe.json').read_text());base=d['results'][0]['command'];flags=base[:base.index('-fsyntax-only')]
gp='runtime/switch/source/lift_session.h';p=S/gp;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',d['source_commit']+':'+gp]))
wrapper=B/'t27-effective.cpp';backend=S/'renderer/base133/layers/01/backend.cpp';probe=S/'tests/t27_submit/backend_probe.inc';wrapper.write_text('#include "'+str(backend)+'"\n#include "'+str(probe)+'"\n')
cmd=[*flags,'-include',str(p),'-fsyntax-only','-MD','-MF',str(O/'t27-effective.d'),str(wrapper)]
r=subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',capture_output=True,text=True);(O/'t27-effective.log').write_text(r.stdout+r.stderr)
result=dict(task='T2099',source_commit=d['source_commit'],command=cmd,rc=r.returncode,diagnostic=r.stderr,backend_sha256=hashlib.sha256(backend.read_bytes()).hexdigest(),probe_sha256=hashlib.sha256(probe.read_bytes()).hexdigest(),forced_existing_declaration=gp,generated_wrapper=wrapper.read_text(),executed=False)
(O/'t27-probe.json').write_text(json.dumps(result,indent=2));print('T27_EFFECTIVE_SYNTAX',r.returncode);print(r.stderr[-3500:])
