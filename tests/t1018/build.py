import hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];T=R/'tests/t1018';O=R/'out/t1018';O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=Path('/home/icasula/e1-t976-thor-calibration/out/t976/build.json');cand=Path('/mnt/v/masseffect/me1-sw2/out/t984/build.json')
for name in ['capture','sample','state','snapshot']:
 subprocess.run(['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread','-I/home/icasula/e2-t897-equivalence/tests/t899','-c',str(T/(name+('.S' if name=='snapshot' else '.c'))),'-o',str(O/(name+'.o'))],check=True)
# Reassemble corpus sources as a byte-exact baseline before replacing only the
# first instruction with a branch. No address shift; local references are covered.
corpus=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1')
for num,pc in [(145,'736500'),(366,'1619f30')]:
 source=corpus/'sources'/('code_%03d.s'%num);orig=corpus/'objects'/('code_%03d.o'%num)
 text=source.read_text();copy=O/('code_%03d.s'%num);copy.write_text(text)
 fresh=O/('baseline_%03d.o'%num)
 subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a',str(copy),'-o',str(fresh)],check=True)
 for obj,out in [(orig,O/'original.text'),(fresh,O/'fresh.text')]:
  subprocess.run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',str(obj),str(out)],check=True)
 assert (O/'original.text').read_bytes()==(O/'fresh.text').read_bytes(),num
 needle='_fn_0x'+pc+':\n    str x30, [sp, #-16]!'
 assert text.count(needle)==1
 copy.write_text(text.replace(needle,'_fn_0x'+pc+':\n    b __wrap__fn_0x'+pc))
 subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a',str(copy),'-o',str(O/('code_%03d.o'%num))],check=True)
parent=json.loads(base.read_text());oldpert=next(x for x in parent['link'] if x.endswith('/perturb.o'))
subprocess.run(['aarch64-linux-gnu-objcopy','--redefine-sym','__wrap_hle_dispatch_frame=t999_parent_hle',oldpert,str(O/'perturb.o')],check=True)
pins={x:sha(x) for x in parent['link'] if x.endswith('.o')}
rows={}
for v,manifest in [('A',base),('B',cand)]:
 m=json.loads(manifest.read_text());cmd=m['link'];new=[]
 for x in cmd:
  if x.endswith('/code_145.o') or x.endswith('/code_366.o'):x=str(O/Path(x).name)
  elif x.endswith('/capture.o'):x=str(O/'capture.o')
  elif x.endswith('/perturb.o'):x=str(O/'perturb.o')
  elif x.startswith('-Wl,-Map='):x='-Wl,-Map='+str(O/(v+'.map'))
  elif x.endswith('/lift-host-t976') or x.endswith('/lift-host-t984'):x=str(O/('lift-host-t1018'+v))
  new.append(x)
 idx=new.index('-Wl,--start-group');new[idx:idx]=[str(O/(n+'.o')) for n in ['sample','state','snapshot']]
 new.extend('-Wl,--wrap='+s for s in ['_recomp_call_shim'])
 with (O/(v+'-link.log')).open('w') as f:subprocess.run(new,stdout=f,stderr=subprocess.STDOUT,check=True)
 rows[v]=dict(link=new,binary_sha256=sha(O/('lift-host-t1018'+v)),parent_manifest=str(manifest),parent_manifest_sha256=sha(manifest))
assert all(sha(x)==h for x,h in pins.items())
(O/'build.json').write_text(json.dumps(dict(variants=rows,source_sha256={p.name:sha(p) for p in T.iterdir() if p.suffix in ['.c','.S']},unchanged_input_objects=pins),indent=2))
print({v:r['binary_sha256'] for v,r in rows.items()})
