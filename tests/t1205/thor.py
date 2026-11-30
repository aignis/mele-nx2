from pathlib import Path
import subprocess,json,shutil,statistics,math
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;P=R/'runtime/switch/profiler';O=R/'out/t1205';D=Path('/mnt/v/masseffect/me1-sw2/out/t1205');D.mkdir(parents=True,exist_ok=True)
a=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];remote='/data/local/tmp/me1-t1205'
def run(cmd):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True);assert not p.returncode,(cmd,p.stderr,p.stdout);return p.stdout
print(run(a+['shell','ps -A | grep -E "lift-host|simpleperf|t1198-guest" || true']),flush=True)
run(a+['shell','mkdir -p '+remote])
for name in ['gate','abi','abi-off']:
 shutil.copyfile(O/name,D/name);run(a+['push','V:/masseffect/me1-sw2/out/t1205/'+name,remote+'/'+name]);run(a+['shell','chmod 755 '+remote+'/'+name]);s=run(a+['shell',remote+'/'+name]);(O/('thor-'+name+'.log')).write_text(s);print(s.strip(),flush=True)
for name,fixture in [('bench',O/'fixture.s'),('original',T/'fixture.s')]:
 run(['aarch64-linux-gnu-gcc','-O2','-static','-pthread','-I'+str(P),P/'profiler.c',P/'bridge.S',fixture,T/'fixture_wrapper.S',T/'bench.c','-o',O/name]);shutil.copyfile(O/name,D/name);run(a+['push','V:/masseffect/me1-sw2/out/t1205/'+name,remote+'/'+name]);run(a+['shell','chmod 755 '+remote+'/'+name])
results=[]
# Fixed order; all results retained. This is synthetic call-boundary cost, not game CPU/f.
for pair in range(8):
 order=[('original',0),('bench',0),('bench',1)]
 if pair%2:order.reverse()
 for binary,mode in order:
  sample_path=remote+'/'+str(pair)+'-'+binary+'-'+str(mode)+'.bin';s=run(a+['shell',remote+'/'+binary+' '+str(mode)+' '+sample_path]);run(a+['pull',sample_path,'V:/masseffect/me1-sw2/out/t1205/']);v=json.loads(s);v.update(pair=pair,binary=binary);results.append(v);(O/'thor-bench.json').write_text(json.dumps(results,indent=2)+'\n');print(pair,binary,mode,v['cpu_ns'],flush=True)
def stats(num,den):
 ratios=[]
 for i in range(8):
  n=next(v for v in results if v['pair']==i and (v['binary'],v['enabled'])==num);d=next(v for v in results if v['pair']==i and (v['binary'],v['enabled'])==den);ratios.append(n['cpu_ns']/d['cpu_ns'])
 logs=[math.log(v) for v in ratios];m=statistics.mean(logs);delta=2.365*statistics.stdev(logs)/math.sqrt(len(logs))
 return dict(ratios=ratios,geomean=math.exp(m),ci95=[math.exp(m-delta),math.exp(m+delta)])
summary=dict(scope='Synthetic recursion, direct/indirect calls and tails; no game workload or gain claim',off_vs_original=stats(('bench',0),('original',0)),on_vs_off=stats(('bench',1),('bench',0)),on_vs_original=stats(('bench',1),('original',0)),sampler_hz=1)
(O/'native-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
