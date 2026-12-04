"""Prepare paired-scope fresh control and counter candidate runs; never modify T3074."""
from pathlib import Path
import json,shutil
R=Path('V:/masseffect/me1-sw2');T=R/'out/t3081';C=T/'control';C.mkdir(exist_ok=True)
for name in ['thor-manifest.json','identity.json','symbols.json','native-symbols.txt','thor.map']:
 shutil.copyfile(R/'out/t3074'/name,C/name)
for mode in ['control','measured']:
 O=T/mode;oldhash='7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c';h=json.loads((O/'identity.json').read_text())['binary']['sha256']
 for name in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(R/'out/t3074'/name,O/name)
 for name in ['launch.py','run.py','collect.py','measure.py','capture.py','reduce.py']:
  s=(R/'out/t3074'/name).read_text().replace('t3074','t3081/'+mode).replace(oldhash,h)
  if name=='capture.py' and mode=='measured':
   s=s.replace("tid=int(b['witness']['pid']);assert tid==pid", "tid=int(b['witness']['pid']);assert tid==pid\ncall(['push',str(O/'dump'),remote+'/dump']);shell('chmod 755 '+remote+'/dump')\nns={l.split()[-1]:int(l.split()[0],16) for l in (O/'native-symbols.txt').read_text().splitlines() if len(l.split())==3}\ndef dump(label):\n shell('kill -USR2 '+str(pid)+'; sleep 0.02');args=' '.join(hex(ns[k])[2:] for k in ['t3081_enabled','t3081_active','t3081_count','t3081_threads']);text=shell(remote+'/dump '+str(pid)+' '+args+' '+remote+'/'+label+'.bin');call(['pull',remote+'/'+label+'.bin',str(O/(label+'.bin'))]);return dict(observer=time.monotonic(),output=text)\n")
   s=s.replace(" begin=snapshot(f'window-{i}-start')"," count_begin=dump(f'count-{i}-begin')\n begin=snapshot(f'window-{i}-start')")
   s=s.replace(" t0=time.monotonic();p=subprocess.run", " t0=time.monotonic();shell('kill -USR1 '+str(pid));enable_observer=time.monotonic();p=subprocess.run")
   s=s.replace(" end=snapshot(f'window-{i}-end')", " disable_observer=time.monotonic();shell('kill -USR2 '+str(pid))\n end=snapshot(f'window-{i}-end')\n count_end=dump(f'count-{i}-end')")
   s=s.replace('begin=begin,end=end,','begin=begin,end=end,count_begin=count_begin,count_end=count_end,enable_observer=enable_observer,disable_observer=disable_observer,')
  (O/name).write_text(s)
print('PREPARED_FRESH_CONTROL_AND_CANDIDATE')
