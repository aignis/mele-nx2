import hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];T=R/'tests/t999';O=R/'out/t999';O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=Path('/home/icasula/e1-t976-thor-calibration/out/t976/build.json');cand=Path('/mnt/v/masseffect/me1-sw2/out/t984/build.json')
for name in ['capture','sample']:
 subprocess.run(['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread','-I/home/icasula/e2-t897-equivalence/tests/t899','-c',str(T/(name+'.c')),'-o',str(O/(name+'.o'))],check=True)
parent=json.loads(base.read_text());oldpert=next(x for x in parent['link'] if x.endswith('/perturb.o'))
subprocess.run(['aarch64-linux-gnu-objcopy','--redefine-sym','__wrap_hle_dispatch_frame=t999_parent_hle',oldpert,str(O/'perturb.o')],check=True)
pins={x:sha(x) for x in parent['link'] if x.endswith('.o')}
rows={}
for v,manifest in [('A',base),('B',cand)]:
 m=json.loads(manifest.read_text());cmd=m['link'];new=[]
 for x in cmd:
  if x.endswith('/capture.o'):x=str(O/'capture.o')
  elif x.endswith('/perturb.o'):x=str(O/'perturb.o')
  elif x.startswith('-Wl,-Map='):x='-Wl,-Map='+str(O/(v+'.map'))
  elif x.endswith('/lift-host-t976') or x.endswith('/lift-host-t984'):x=str(O/('lift-host-t999'+v))
  new.append(x)
 new.append(str(O/'sample.o'))
 with (O/(v+'-link.log')).open('w') as f:subprocess.run(new,stdout=f,stderr=subprocess.STDOUT,check=True)
 rows[v]=dict(link=new,binary_sha256=sha(O/('lift-host-t999'+v)),parent_manifest=str(manifest),parent_manifest_sha256=sha(manifest))
assert all(sha(x)==h for x,h in pins.items())
(O/'build.json').write_text(json.dumps(dict(variants=rows,source_sha256={p.name:sha(p) for p in T.glob('*.c')},unchanged_input_objects=pins),indent=2))
print({v:r['binary_sha256'] for v,r in rows.items()})
