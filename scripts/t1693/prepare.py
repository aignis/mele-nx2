from pathlib import Path
import json,subprocess,hashlib,zipfile,sys
r=Path('/mnt/v/masseffect/me1-sw2');w=Path('/mnt/v/masseffect/wt-e1-native-compose');o=r/'out/profile-owner-fix';t=Path('/tmp/me1-build/t1693');t.mkdir(parents=True,exist_ok=True)
p=w/'scripts/t1693/runtime_lift.c'
s=Path('/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source/runtime_lift.c').read_text()
assert 'lift_guest_context_activate' not in s
s=s.replace('#include "capture.h"','#include "capture.h"\n#include "guest_context.h"')
s=s.replace('        Result tr = threadCreate(', '        /* The initializer owns the context; release before the guest can start.\n         * On creation/start failure it remains unbound: no guest is running. */\n        lift_guest_context_activate(NULL);\n        Result tr = threadCreate(')
p.write_text(s)
commands=json.loads((r/'out/124-terminal-runtime/evidence/compile-commands.json').read_text());cmd=next(c for c in commands if any(x.endswith('/runtime_lift.c') for x in c))
cmd=cmd[:cmd.index('-c')];cmd=[x for x in cmd if x!='-MD'];cmd+=['-MD','-MF',str(t/'runtime_lift.d'),'-c',str(p),'-o',str(t/'runtime_lift.o')]
sys.path.insert(0,str(w/'scripts'));from compile_with_receipt import parse_depfile
pre=cmd[:cmd.index('-c')]+['-M',str(p)];a=subprocess.run(pre,capture_output=True,text=True);assert a.returncode==0,a.stderr
headers=[]
for f in parse_depfile(str(t/'runtime_lift.d')):
 f=Path(f).resolve()
 if f==p:continue
 data=f.read_bytes();gp='scripts/t1693/dependencies/'+hashlib.sha256(data).hexdigest()+'/'+f.name;d=w/gp;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(data);headers.append([gp,str(f)])
(o/'build-job.json').write_text(json.dumps(dict(command=cmd,source=str(p),source_git='scripts/t1693/runtime_lift.c',object=str(t/'runtime_lift.o'),depfile=str(t/'runtime_lift.d'),headers=headers),indent=2))
print('frozen headers',len(headers))
