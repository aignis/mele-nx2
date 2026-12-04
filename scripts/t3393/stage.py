import json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/me1-sw2/.relevo/worktrees/t2432-collector');G=['git','--git-dir='+str(R/'.git')];rec=json.loads((R/'out/t2048-thor-f1/main.receipt.json').read_text());D=W/'scripts/t3393/source';D.mkdir(exist_ok=True)
for x in rec['sources']+rec['headers']:
 data=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);(D/Path(x['git_path']).name).write_bytes(data)
p=D/'witness.h';s=p.read_text();old=s
# Constant opt-in: default retains original stop decision, with no new instrumentation.
s='#ifndef T3393_IME_GATE\n#define T3393_IME_GATE 0\n#endif\n'+s
s=s.replace('if(match || candidate)', 'if(match || (candidate && !T3393_IME_GATE))').replace('(match||candidate)?"disabled":"continues",(match||candidate)', '(match||(candidate&&!T3393_IME_GATE))?"disabled":"continues",(match||(candidate&&!T3393_IME_GATE))')
assert s.count('!T3393_IME_GATE')==3
undo=s.split('#endif\n',1)[1].replace('if(match || (candidate && !T3393_IME_GATE))','if(match || candidate)').replace('(match||(candidate&&!T3393_IME_GATE))?"disabled":"continues",(match||(candidate&&!T3393_IME_GATE))','(match||candidate)?"disabled":"continues",(match||candidate)');assert undo==old
p.write_text(s)
print('PASS frozen main/four headers; only explicit witness stop policy changed')
