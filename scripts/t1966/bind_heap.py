import os
from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');m=json.loads((O/'manifest.json').read_text());binary=m['binary']['path']
assert hashlib.sha256(Path(binary).read_bytes()).hexdigest()==m['binary']['sha256']
want=['lift_heap_free','lift_heap_malloc','lift_heap_calloc','lift_heap_memalign','lift_heap_realloc','lift_heap_dispatch','lift_fast_heap_malloc','lift_fast_heap_calloc','lift_fast_heap_realloc'];names=set(want+['__wrap_'+x for x in want]);found={}
p=subprocess.Popen(['aarch64-linux-gnu-nm','--defined-only',binary],stdout=subprocess.PIPE,text=True)
for line in p.stdout:
 x=line.split()
 if len(x)==3 and x[2] in names:assert x[2] not in found;found[x[2]]=dict(address=x[0],binding=x[1])
assert p.wait()==0 and set(found)==names and all(x['binding']=='T' for x in found.values())
proof={}
for symbol,target in [('lift_heap_dispatch','__wrap_lift_heap_malloc'),('lift_fast_heap_malloc','__wrap_lift_heap_malloc'),('lift_fast_heap_calloc','__wrap_lift_heap_calloc'),('lift_fast_heap_free','__wrap_lift_heap_free'),('lift_fast_heap_realloc','heap_realloc_notify.constprop.0'),('heap_realloc_notify.constprop.0','__wrap_lift_heap_realloc'),('host_shim_hit','__wrap_lift_heap_dispatch')]:
 p=subprocess.run(['aarch64-linux-gnu-objdump','-d','--disassemble='+symbol,binary],capture_output=True,text=True,check=True)
 (O/(symbol+'-binding.asm')).write_text(p.stdout)
 assert '<'+target+'>' in p.stdout,(symbol,target)
 proof[symbol]=dict(target=target,disassembly_sha256=hashlib.sha256(p.stdout.encode()).hexdigest())
retained=[x for x in m['retained_inputs'] if Path(x['path']).name in ['lift_heap.o','lift_heap_core.o']]
assert len(retained)==2 # Includes original provider as preserved baseline, not selected replacement
for x in retained:assert hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']
(O/'heap-binding.json').write_text(json.dumps(dict(binary_sha256=m['binary']['sha256'],symbols=found,external_calls=proof,retained_provider_objects=retained,header_abi_sha256='4cd8845632404fa7a7b6cc4a4c488b1a9c73bbdd58ec4e3da837af471fd2e02c'),indent=2)+'\n');print('PASS_EFFECTIVE_HEAP_BINDING')
