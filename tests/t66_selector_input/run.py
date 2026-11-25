
from pathlib import Path
import subprocess,json,hashlib,sys
repo=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir();results=[]
source=repo/'runtime/switch/source'
cmd=['/usr/bin/clang-19','-std=c11','-D_POSIX_C_SOURCE=200809L','-O2','-I'+str(source),str(Path(__file__).parent/'pad_sequence.c'),str(source/'lift_hle_io.c'),str(source/'overlay.c'),'-o',str(out/'pad-sequence')]
for label,c,expected in [('build',cmd,0),('positive',[str(out/'pad-sequence')],0),('extra-confirm-negative',[str(out/'pad-sequence'),'negative'],42)]:
 p=subprocess.run(c,capture_output=True,text=True,timeout=30);(out/(label+'.log')).write_text(p.stdout+p.stderr)
 results.append(dict(label=label,command=c,exit=p.returncode,expected=expected));(out/'results.json').write_text(json.dumps(results,indent=2))
 print(label,p.returncode,flush=True);assert p.returncode==expected
identity=dict(base='4d323e0501fa5985a08333b0a0f3d15590f04826',binary_sha256=hashlib.sha256((out/'pad-sequence').read_bytes()).hexdigest(),source_hashes={str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [source/'lift_hle_io.c',source/'lift_hle_io.h',source/'overlay.c',Path(__file__).parent/'pad_sequence.c']},scope='Real 09 scePad HLE contract with controlled clock; no game, PM4, model or selector capture.')
(out/'identity.json').write_text(json.dumps(identity,indent=2))
