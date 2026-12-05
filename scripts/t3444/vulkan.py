"""T3444 native Vulkan pair adapted from the preserved T3396 recipe.
No QEMU/console claim. Same frozen consumers and headers; guard is the delta.
"""
from pathlib import Path
import hashlib,subprocess,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3444';O.mkdir(exist_ok=True)
nro=R/'out/t3439/T3439-N3.3-BLACKBOX-ME1.nro';expected='8f68c2ed136abfc12a1d8c141966278418688b93d48794348d3caf6e1768e712';assert hashlib.sha256(nro.read_bytes()).hexdigest()==expected
recipe=R/'out/t3396/build_run.py';original=recipe.read_text();digest=hashlib.sha256(recipe.read_bytes()).hexdigest()
for mode,guard in [('control',0),('variant',1)]:
 s=original.replace("O=R/'out/t3396'", "O=R/'out/t3444/"+mode+"'").replace("B=Path('/tmp/me1-build/t3396')", "B=Path('/tmp/me1-build/t3444-vulkan/"+mode+"')").replace("O.mkdir(exist_ok=True)","O.mkdir(parents=True,exist_ok=True)")
 s=s.replace("(O/'native-vulkan-deps.txt')", "(R/'out/t3396/native-vulkan-deps.txt')")
 s=s.replace("cmd=[x.replace('/tmp/me1-build/t2708',str(B))", "cmd=[x.replace('/tmp/me1-build/t2708',str(B))")
 anchor="sys.path.insert(0,str(S/'scripts/t1987'))"
 inject='''# Both pair members consume exact candidate headers, differing only by guard.
HEADER_COMMIT='107e14a7d4ef601ca6347480cc0597949577a852'
header_rows=[]
for n in ['commands116.h','blackbox116.h','journal115.h','va1354.h','sparse1357.h']:
 gp='renderer/base133/layers/01/'+n;data=git(R,'show',HEADER_COMMIT+':'+gp)
 for dest in [S/gp,T/n]:
  dest.write_bytes(data);origin[str(dest.resolve())]=(str(R),HEADER_COMMIT,gp)
 header_rows.append(dict(path=gp,sha256=hashlib.sha256(data).hexdigest()))
assert '#define VK_HEADER_VERSION 330' in (B/'vulkan/include/vulkan/vulkan_core.h').read_text()
for job in jobs:job['command'].append('-DT3367_BLACKBOX_GUARD=GUARD_VALUE')
(O/'headers.json').write_text(json.dumps(dict(commit=HEADER_COMMIT,headers=header_rows,guard=GUARD_VALUE),indent=2))
'''.replace('GUARD_VALUE',str(guard))
 s=s.replace(anchor,inject+'\n'+anchor)
 # Add an explicit dynamic-provider fixture, shared by all consumers.
 anchor="cmd=link['command'].copy()"
 inject='''provider=B/'off_provider.cpp';provider.write_text('#include <atomic>\\n#include <cstdio>\\nstatic std::atomic<unsigned long long> calls{};\\nextern "C" __attribute__((noinline)) int lift_diag_enabled(){++calls;return 0;}\\nstruct Receipt{~Receipt(){std::fprintf(stderr,"T3444_OFF provider=0 calls=%llu\\\\n",calls.load());}} receipt;\\n')
provider_obj=O/'off_provider.o';pcmd=['clang++-19','-std=c++23','-O2','-stdlib=libc++','-c',str(provider),'-o',str(provider_obj)];subprocess.run(pcmd,check=True)
(O/'provider.json').write_text(json.dumps(dict(source=provider.read_text(),source_sha256=sha(provider),command=pcmd,object_sha256=sha(provider_obj)),indent=2))
'''
 s=s.replace(anchor,inject+'\n'+anchor+";cmd.insert(1,str(provider_obj))")
 s=s.replace("binary=O/'replay-coherent'", "binary=O/'replay-coherent'")
 s=s.replace("'/out/t3396/replay-coherent.map'", "'/out/t3444/"+mode+"/replay-coherent.map'")
 # Both runs retain the same working directory/configuration; snapshot outputs separately.
 s += '''\noutputs=O/'outputs';outputs.mkdir(exist_ok=True)
for p in Path(hist['cwd']).iterdir():
 if p.is_file() and p.name.startswith(('present-','candidate')):shutil.copyfile(p,outputs/p.name)
(O/'recipe-origin.json').write_text(json.dumps(dict(path='out/t3396/build_run.py',sha256='RECIPE_SHA',adaptation='native pair; exact candidate headers, coherent Vulkan 330 consumers, explicit OFF provider'),indent=2))
'''.replace('RECIPE_SHA',digest)
 dest=O/(mode+'-build_run.py');dest.write_text(s)
 p=subprocess.run([sys.executable,str(dest)],stdout=(O/(mode+'-build.log')).open('w'),stderr=subprocess.STDOUT)
 print(mode,'rc',p.returncode,flush=True)
 if p.returncode:sys.exit(p.returncode)

assert hashlib.sha256(nro.read_bytes()).hexdigest()==expected
