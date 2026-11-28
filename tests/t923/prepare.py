import hashlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import space
out=ROOT/'out/t923';out.mkdir(exist_ok=False);space()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name,cwd=None):
 with (out/(name+'.log')).open('w') as log:subprocess.run(list(map(str,cmd)),cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True)
base=ROOT/'out/t899/integration-03/build';b=json.loads((ROOT/'out/t921/build.json').read_text())
project=out/'project';shutil.copytree(b['project'],project)
for rel in ['runtime/bare/libc_shims.c','runtime/bare/hle_counts.h','runtime/switch/source/lift_dispatch.c','runtime/switch/source/lift_hle_counts.h','runtime/switch/source/lift_hle_counts_impl.h','scripts/gen_fast_trampoline.py']:
 if (project/rel).exists():
  prior=subprocess.check_output(['git','show','1df4462a^:'+rel],cwd=ROOT)
  assert (project/rel).read_bytes()==prior,rel
 shutil.copy2(ROOT/rel,project/rel)
mf=project/'runtime/host/Makefile';s=mf.read_bytes().decode();s=s.replace('-DLIFT_SYNC_CHECKS%,$(EXTRA_CFLAGS))','-DLIFT_SYNC_CHECKS% -DLIFT_HLE_COUNTS%,$(EXTRA_CFLAGS))');mf.write_bytes(s.encode())
build=out/'build';shutil.copytree(base/'build',build)
commands=json.loads((base/'commands.json').read_text());old=next(x['command'] for x in commands if x['name']=='host-build')
targets=[str(build/(x+'.o')) for x in ['lift_dispatch','sw_libc_shims','sw_trampoline']]
cmd=[x.replace('BUILD='+str(base/'build'),'BUILD='+str(build))+' -DLIFT_HLE_COUNTS' if x.startswith('EXTRA_CFLAGS=') else x.replace('BUILD='+str(base/'build'),'BUILD='+str(build)) for x in old if x!='bench-objects']
cmd+=targets;run(cmd,'objects',project/'runtime/host')
flags=['-O2','-g','-fno-omit-frame-pointer','-pthread']
run(['aarch64-linux-gnu-gcc',*flags,'-c',ROOT/'tests/t899/capture.c','-o',out/'capture.o'],'capture')
run(['aarch64-linux-gnu-gcc',*flags,'-DLIFT_HLE_COUNTS','-I'+str(project/'runtime/switch/source'),'-c',ROOT/'tests/t923/counts.c','-o',out/'counts.o'],'counts')
link=next(x['command'] for x in commands if x['name']=='seeded-link');replace={str(base/'build'/Path(x).name):x for x in targets}
replace.update({str(base/'perturb.o'):str(ROOT/'out/t921/perturb.o'),str(base/'capture.o'):str(out/'capture.o'),str(base/'lift-host-t344'):str(out/'lift-host-t344')})
cmd=[replace.get(x,'-Wl,-Map='+str(out/'link.map') if x.startswith('-Wl,-Map=') else x) for x in link];cmd.insert(cmd.index('-Wl,--start-group'),str(out/'counts.o'));run(cmd,'link')
b.update(binary=str(out/'lift-host-t344'),binary_sha256=sha(out/'lift-host-t344'),project=str(project))
for row in b['objects']:
 path=replace.get(row['path'],row['path']);row.update(path=path,sha256=sha(path))
b['objects'].append(dict(path=str(out/'counts.o'),sha256=sha(out/'counts.o')))
for mode in [0,1]:
 b['t923_hle_counts']=mode;(out/('on.json' if mode else 'off.json')).write_text(json.dumps(b,indent=2))
space();print('T923 READY')
