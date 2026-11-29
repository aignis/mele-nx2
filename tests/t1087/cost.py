from pathlib import Path
import subprocess,json,re,statistics,math
W=Path('/mnt/v/masseffect/me1-sw2/out/t1087');O=W/'cost01';command=(O/'command.txt').read_text();adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];runs=[(O/'thor.log').read_text()]
assert not (O/'repeats.json').exists(),'preserve previous measurements'
for i in range(7):
 v=subprocess.run(adb+['shell',command],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60);assert v.returncode==0; (O/('repeat%d.log'%(i+2))).write_text(v.stdout);runs.append(v.stdout)
ratios=[]
for text in runs:
 assert 'failures=0' in text and 'trials=64000' in text and 'COVERAGE' not in text
 a,b=[int(x) for x in re.search(r'arm_ns=(\d+) cpp_ns=(\d+)',text).groups()];ratios.append(b/a)
logs=[math.log(x) for x in ratios];mean=statistics.mean(logs);width=2.364624251*statistics.stdev(logs)/math.sqrt(8)
r=dict(repeats=8,real_states=32,invocations_per_repeat=64000,ratios=ratios,geomean=math.exp(mean),ci95=[math.exp(mean-width),math.exp(mean+width)],scope='Auxiliary core only. Full register/SIMD ABI transitions included in both variants. Setup, verification, memory restoration and clock calls excluded from accumulated core timing; clock overhead still present. No verifier, guards or coverage in the timed core. ARM/C++ order alternates each invocation. No whole-frame speedup follows.')
(O/'repeats.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
