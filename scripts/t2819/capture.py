"""Three comparable windows; raw snapshots and inclusive main-thread route counters."""
from pathlib import Path
import sys,time,json,struct
O=Path('RUN_DIRECTORY');sys.argv=['capture','t2819/'+O.name]
exec(compile((O/'measure.py').read_text().split("if __name__=='__main__':")[0],str(O/'measure.py'),'exec'))
def counters(label):
 if 't2819_rows' not in syms:return
 a=syms['t2819_rows'];size=8192*88
 pieces=memory([(a+i,min(4096,size-i)) for i in range(0,size,4096)])
 raw=b''.join(pieces[a+i] for i in range(0,size,4096));rows=[]
 for i in range(8192):
  v=struct.unpack_from('<11Q',raw,i*88)
  if v[0]:rows.append(dict(key=hex(v[0]),name_pointer=v[1],count=list(v[2:5]),wall_ticks=list(v[5:8]),cpu_ns=list(v[8:11])))
 names=memory([(r['name_pointer'],128) for r in rows if r['name_pointer']])
 for r in rows:r['name']=names.get(r['name_pointer'],b'').split(b'\0')[0].decode(errors='replace')
 extra=memory([(syms[k],8) for k in ['t2819_overflow','t2819_completed','t2819_frequency']])
 result=dict(label=label,host_monotonic=time.monotonic(),rows=rows,**{k:int.from_bytes(extra[syms[k]],'little') for k in ['t2819_overflow','t2819_completed','t2819_frequency']})
 with (O/'route-snapshots.jsonl').open('a') as f:f.write(json.dumps(result)+'\n')
a=snapshot('stabilization-start');time.sleep(30);b=snapshot('stabilization-end');assert a['witness']['transform_hex']==b['witness']['transform_hex']
for i in range(1,4):
 counters(f'window-{i}-start');begin=snapshot(f'window-{i}-start');deadline=time.monotonic()+60
 while time.monotonic()<deadline:
  text=shell('for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq; done; for p in /sys/class/thermal/thermal_zone*; do echo THERMAL:$p; cat $p/temp; done')
  with (O/'clocks.jsonl').open('a') as f:f.write(json.dumps(dict(monotonic=time.monotonic(),observed=text))+'\n')
  time.sleep(min(2,max(0,deadline-time.monotonic())))
 end=snapshot(f'window-{i}-end');counters(f'window-{i}-end');assert begin['witness']['transform_hex']==end['witness']['transform_hex']
print('THREE_WINDOWS_COMPLETE',flush=True)
