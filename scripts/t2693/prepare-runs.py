"""Prepare 8 consecutive OFF/ON pairs, preserving typed Normandy gates."""
from pathlib import Path
import json,shutil,struct,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2693-final';A=R/'out/t2555-thor-c-emitter/run-0-off'
for mode in ['off','on']:
 d=O/mode;b=(d/'thor.elf').read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
 def word(v):
  for i in range(n):
   typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
   if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
  raise ValueError(v)
 m=json.loads((d/'thor-manifest.json').read_text());s=json.loads((d/'symbols.json').read_text())
 rows=m['application_probes']+m['task_probes']+[m['ret_probe']]
 for row in rows:assert word(int(row['host_pc'],16))==int(row['original'],16),row
 assert word(s['t2693_enabled'])==int(mode=='on')
 (d/'probe-check.json').write_text(json.dumps(dict(status='PASS',probes=len(rows),selector=int(mode=='on'),binary_sha256=hashlib.sha256(b).hexdigest()),indent=2))
for i in range(16):
 mode='on' if i%2 else 'off';d=O/('pair-run-'+str(i)+'-'+mode);d.mkdir(exist_ok=False);rel=d.relative_to(R/'out').as_posix()
 for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(A/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/mode/n,d/n)
 h=json.loads((d/'thor-manifest.json').read_text())['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py']:
  s=(A/n).read_text().replace('t2555-thor-c-emitter/run-0-off',rel).replace('38577a8c74ef6613fb7334f01975ecfed63d6e757c387797f0611aafdad52375',h)
  if n=='run.py':s=s.replace("'nosample'","'sample'")
  if n=='measure.py':
   s=s.replace('--duration 185','--duration 60')
   s=s.replace("(O/'perf-report.txt').write_text(text)","(O/'perf-report.txt').write_text(text)\n  text=shell('simpleperf report -i '+remote+'/cpu.perf --sort tid,dso,symbol --percent-limit 0 --raw-period -n --csv');(O/'self-report.csv').write_text(text)")
   s=s.replace('t2548_enabled','t2693_enabled').replace("==0;threads=","=="+str(int(mode=='on'))+";threads=")
   s=s.replace("a += [(syms['g_threads']", "a += [(v,8) for k,v in syms.items() if k.startswith('t2693_') and k not in ['t2693_enabled','t2693_targets']]\n a += [(syms['g_threads']")
   s=s.replace('rec=dict(label=label,','extra={k:int.from_bytes(m[v],\'little\') for k,v in syms.items() if k.startswith(\'t2693_\') and k not in [\'t2693_enabled\',\'t2693_targets\']}\n if extra[\'t2693_dispatch_count\']:\n  size=min(extra[\'t2693_dispatch_count\'],4096)*8;raw=memory([(syms[\'t2693_targets\'],size)])[syms[\'t2693_targets\']];extra[\'targets\']=sorted(set(struct.unpack(\'<\'+\'Q\'*(size//8),raw)))\n rec=dict(tree=extra,label=label,')
   if mode=='on':s=s.replace("last=snapshot('stabilization-end');", "last=snapshot('stabilization-end');assert last['tree']['t2693_c_entries']>0 and last['tree']['t2693_c_child_entries']>0;")
   s=s.replace("while time.monotonic()<deadline:time.sleep(min(1,deadline-time.monotonic()))", """while time.monotonic()<deadline:
   text=shell('for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq; done; for p in /sys/class/thermal/thermal_zone*; do echo THERMAL:$p; cat $p/temp; done')
   with (O/'clocks.jsonl').open('a') as f:f.write(json.dumps(dict(monotonic=time.monotonic(),observed=text))+'\\n')
   time.sleep(min(2,max(0,deadline-time.monotonic())))""")
  (d/n).write_text(s)
  compile(s,str(d/n),'exec')
print('PROBES_AND_RUNS_PASS')
