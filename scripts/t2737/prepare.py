"""Prepare immutable bank scripts from T2693, removing C counters and sampling."""
from pathlib import Path
import json,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2737';src=R/'out/t2693-final/pair-run-0-off'
assert json.loads((O/'qemu/receipt.json').read_text())['status']=='PASS_REUSED_DIRECTED_BANKS'
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';d.mkdir(exist_ok=False);rel='t2737/'+d.name
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(src/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/mode/n,d/n)
 manifest=json.loads((d/'thor-manifest.json').read_text());h=manifest['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py']:
  text=(src/n).read_text().replace('t2693-final/pair-run-0-off',rel).replace('69433c1c63246c91eee85b53fba723ff16e74344fa2251d547793cf069ee9bf0',h)
  if n=='launch.py':text=text.replace("env=dict(prior['environment']);", "env=dict(prior['environment']);env['ME1_GFX_DIAG']='0';")
  if n=='run.py':text=text.replace("'sample'","'no-sample'")
  if n=='measure.py':
   start=text.index(" a=[(syms['vo_flips']");end=text.index(" slots=[]",start)
   text=text[:start]+" a=[(syms['vo_flips'],8)]\n a += [(syms['g_threads']+i*263744+1472,120) for i in range(48)]\n m=memory(a);threads=shell('for t in /proc/'+str(pid)+'/task/*; do echo TID ${t##*/}; cat $t/stat $t/schedstat $t/wchan; echo; done')\n"+text[end:]
   start=text.index(' extra=');end=text.index(' rec=',start);text=text[:start]+' extra={}\n'+text[end:]
  (d/n).write_text(text)
print('PREPARED_16_NO_SAMPLING_NO_C_COUNTERS')
