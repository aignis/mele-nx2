"""Prepare six alternating, independent, typed Normandy windows."""
from pathlib import Path
import json,shutil,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2555-thor-c-emitter';A=R/'out/t2438-thor2/candidate'
for i in range(6):
 mode='on' if i%2 else 'off';d=O/('run-'+str(i)+'-'+mode);d.mkdir(exist_ok=False);rel=d.relative_to(R/'out').as_posix()
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(A/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/mode/n,d/n)
 h=json.loads((d/'thor-manifest.json').read_text())['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py']:
  s=(A/n).read_text().replace('t2438-thor2/candidate',rel).replace('260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2',h)
  if n=='run.py':
   s=s.replace("W=Path('V:\\\\masseffect\\\\me1-sw2\\\\out\\\\wt-e2-fixed')",'W=Path('+repr(str(W))+')')
   s=s.replace("'sample'","'nosample'")
   start=s.index(' subprocess.run([sys.executable,str(O/\'analyze.py\')');end=s.index('except Exception as error:',start);s=s[:start]+s[end:]
  if n=='measure.py':
   s=s.replace('range(3)','range(1)')
   s=s.replace("a=[(syms['vo_flips'],8)]","a=[(syms['vo_flips'],8),(syms['t2548_enabled'],4)]")
   s=s.replace("m=memory(a);threads=","m=memory(a);assert int.from_bytes(m[syms['t2548_enabled']],'little')=="+str(int(mode=='on'))+";threads=")
  (d/n).write_text(s)
print('RUNS_PREPARED')
