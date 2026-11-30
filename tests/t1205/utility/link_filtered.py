from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;O=R/'out/t1205/utility';P=R/'runtime/switch/profiler';m=json.loads((O/'build.json').read_text());c=m['corrected_link'][:];commands=[]
for name,source in [('profiler-filtered',P/'profiler.c'),('monitor-filtered',T/'monitor_filtered.c')]:
 cmd=['aarch64-linux-gnu-gcc','-O2','-g','-DPF_RECORDS=8192','-DPF_DEPTH=512','-I'+str(P),'-c',str(source),'-o',str(O/(name+'.o'))];subprocess.run(cmd,check=True);commands.append(cmd)
for old,new in [('profiler','profiler-filtered'),('monitor','monitor-filtered')]:c[c.index(str(O/(old+'.o')))]=str(O/(new+'.o'))
c[c.index('-o')+1]=str(O/'lift-filtered');c=[('-Wl,-Map='+str(O/'filtered.map')) if x.startswith('-Wl,-Map=') else x for x in c]
c+=['-Wl,--wrap=call_guest_cb']
# Relink with the explicit existing host-to-guest callback contract.
with (O/'filtered-link.log').open('w') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
m['variants']['filtered']=dict(binary=str(O/'lift-filtered'),sha256=hashlib.sha256((O/'lift-filtered').read_bytes()).hexdigest());m['filtered_commands']=commands+[c];(O/'build.json').write_text(json.dumps(m,indent=2));print('FILTERED LINK PASS',flush=True)
