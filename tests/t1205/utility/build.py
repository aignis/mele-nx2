from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;O=R/'out/t1205/utility';O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads(Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json').read_text())['variants']['control'];assert sha(v['binary'])==v['sha256']
P=R/'runtime/switch/profiler';commands=[]
def run(c):
 commands.append(list(map(str,c)))
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
for name,path in [('monitor',T/'monitor.c'),('profiler',P/'profiler.c'),('bridge',P/'bridge.S')]:run(['aarch64-linux-gnu-gcc','-O2','-g','-march=armv8.4-a','-I'+str(P),'-c',str(path),'-o',str(O/(name+'.o'))])
base=v['commands'][1][:]
for suffix,renames in [('perturb.o',['__wrap_hle_dispatch_frame=base_hle']),('capture.o',['t899_flip=base_flip'])]:
 old=next(x for x in base if x.endswith('/'+suffix));out=O/suffix;run(['aarch64-linux-gnu-objcopy']+sum([['--redefine-sym',x] for x in renames],[])+[old,str(out)]);base[base.index(old)]=str(out)
base += [str(O/(x+'.o')) for x in ['monitor','profiler','bridge']]+['-Wl,--wrap='+x for x in ['main','call_guest_prologue','call_guest_thread','lift_guest_context_activate','lift_guest_context_reset','pf_event']]
variants={}
corpus=json.loads(Path('/home/icasula/e1-t1205-profiler/out/t1205/corpus.json').read_text());entries={Path(x['name']).stem:x for x in corpus['objects']}
for label in ['original','instrumented']:
 link=base[:];link[link.index('-o')+1]=str(O/('lift-'+label));link=[('-Wl,-Map='+str(O/(label+'.map'))) if x.startswith('-Wl,-Map=') else x for x in link]
 if label=='instrumented':
  for i,x in enumerate(link):
   if Path(x).stem in entries and x.endswith('.o'):
    e=entries[Path(x).stem];assert sha(x)==e['reference_sha256'];link[i]='/home/icasula/e1-t1205-profiler/out/t1205/objects/'+Path(x).name;assert sha(link[i])==e['object_sha256']
 run(link);variants[label]=dict(binary=link[link.index('-o')+1],sha256=sha(link[link.index('-o')+1]))
(O/'build.json').write_text(json.dumps(dict(variants=variants,reference=v['sha256'],adapter='85863e1b',commands=commands),indent=2))
print('BUILD PASS',variants,flush=True)
