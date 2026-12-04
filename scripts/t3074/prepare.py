"""Prepare bounded same-save three-window capture from immutable T3057 protocol."""
from pathlib import Path
import json,subprocess
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3074';old='93612fdbcd48ee86b62c82464d87c84f8daa37ae6033d4a65ed0229440854921'
h=json.loads((O/'identity.json').read_text())['binary']['sha256']
for n in ['save-inventory.json','heap-test.json','task-test.json']:(O/n).write_bytes((R/'out/t3057'/n).read_bytes())
for n in ['launch.py','run.py','collect.py','measure.py','capture.py','reduce.py']:
 s=(R/'out/t3057'/n).read_text().replace('t3057','t3074').replace(old,h)
 if n=='reduce.py':s=s.replace("S=R/'out/t2772'","S=O").replace('including waits and unknown','including unknown; blocked waits and kernel CPU are excluded by cpu-clock:u')
 if n=='capture.py':
  # Record frequency/thermal at the same sequential observer boundaries.
  s=s.replace(" begin=snapshot(f'window-{i}-start')"," begin=snapshot(f'window-{i}-start')\n clocks_begin=shell('for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq; done; for p in /sys/class/thermal/thermal_zone*; do echo THERMAL:$p; cat $p/temp; done')")
  s=s.replace(" end=snapshot(f'window-{i}-end')"," end=snapshot(f'window-{i}-end')\n clocks_end=shell('for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq; done; for p in /sys/class/thermal/thermal_zone*; do echo THERMAL:$p; cat $p/temp; done')")
  s=s.replace('begin=begin,end=end','begin=begin,end=end,clocks_begin=clocks_begin,clocks_end=clocks_end')
 (O/n).write_text(s)
print('PREPARED',h)
