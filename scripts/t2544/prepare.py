"""Prepare one exact F4 run using previously validated restoration protocol."""
from pathlib import Path
import shutil,hashlib,json
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2544-thor-selfcpu';O.mkdir(exist_ok=True);A=R/'out/t2438-thor2/candidate'
for n in ['thor-manifest.json','save-inventory.json','heap-test.json','task-test.json','symbols.json','analyze.py']:
 shutil.copyfile(A/n,O/n)
for n in ['launch.py','collect.py','measure.py','run.py']:
 s=(A/n).read_text().replace('t2438-thor2/candidate','t2544-thor-selfcpu')
 if n=='run.py':
  start=s.index(' subprocess.run([sys.executable,str(O/\'measure.py\')');end=s.index('except Exception as error:',start)
  s=s[:start]+" subprocess.run([sys.executable,str(W/'scripts/t2544/capture.py')],check=True)\n"+s[end:]
  s=s.replace("W=Path('V:\\\\masseffect\\\\me1-sw2\\\\out\\\\wt-e2-fixed')",'W=Path('+repr(str(W))+')')
 (O/n).write_text(s)
m=json.loads((O/'thor-manifest.json').read_text());exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert hashlib.sha256(exe.read_bytes()).hexdigest()==m['binary']['sha256']=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
print(O)
