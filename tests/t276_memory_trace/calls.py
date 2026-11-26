from pathlib import Path
import subprocess,tempfile,json,re,os
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence';S=R/'runtime/switch/source';D=R/'renderer/switch_videocore/diagnostics';U=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-2000:])
run(['gcc','-O2','-c',S/'lift_session.c','-o',O/'session.o'],'session')
run(['gcc','-O2','-D__real_malloc=t276_test_malloc','-c',S/'lift_memory_alloc.c','-o',O/'cpu-wrap.o'],'cpu-wrap')
run(['gcc','-O2','-I'+str(S),T/'cpu_calls.c',O/'cpu-wrap.o',O/'session.o','-o',O/'cpu-calls'],'cpu-build')
(O/'vma.cpp').write_text('#define VMA_IMPLEMENTATION\n#include <vk_mem_alloc.h>\n')
flags=['-std=c++20','-O2','-pthread','-I'+str(S),'-I'+str(D),'-I'+str(U/'vma/include'),'-I'+str(U/'vulkan-headers/include')]
run(['g++',*flags,T/'gpu_calls.cpp',O/'vma.cpp',D/'t276_vma_trace.cpp',D/'t196_buffer_diag.cpp',O/'session.o','-Wl,--wrap=vmaCreateBuffer,--wrap=vmaCreateImage','-lvulkan','-o',O/'gpu-calls'],'gpu-build')
env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
rows=[]
for domain,modes in [('cpu',['success','oom','abort']),('gpu',['success','internal_oom','driver_oom','abort'])]:
 for mode in modes:
  root=Path(tempfile.mkdtemp(prefix=domain+'-'+mode+'-',dir=O));p=subprocess.run([str(O/(domain+'-calls')),str(root),mode],cwd=root,env=env,capture_output=True,text=True,timeout=30)
  f=next(root.rglob('emergency.log'));text=f.read_text();events=[dict(re.findall(r'(\w+)=(\S+)',l)) for l in text.splitlines() if l.startswith('MEM ')]
  before=[x for x in events if x['phase']=='before'];after=[x for x in events if x['phase']=='after'];assert before
  if mode=='abort':assert p.returncode!=0 and before[-1]['id'] not in {x['id'] for x in after}
  else:assert p.returncode==0,(domain,mode,p.stderr);assert len(before)==len(after)
  if domain=='gpu':
   vma=[x for x in before if x['origin']=='VMA.buffer'];driver=[x for x in before if x['origin']=='driver.vkAllocateMemory'];assert vma and vma[0]['parent']==before[0]['id']
   if mode=='internal_oom':assert not driver
   else:assert driver and all(x['parent']==vma[0]['id'] for x in driver)
  if mode in ['oom','driver_oom','internal_oom']:assert any(int(x['result'])<0 for x in after)
  (E/(domain+'-'+mode+'-memory.log')).write_text(text);rows.append(dict(domain=domain,mode=mode,returncode=p.returncode,before=len(before),after=len(after)))
(E/'call-results.json').write_text(json.dumps(dict(status='PASS',scope='production CPU/VMA/driver wrappers, real Vulkan lavapipe plus injected driver OOM/abort; CPU uses production wrapper with injected malloc return/abort',cases=rows),indent=2))
print(json.dumps(rows,indent=2))

# Test shared Vulkan dispatcher boundaries for shader/graphics/compute creation.
run(['g++','-std=c++20','-O2','-I'+str(S),'-I'+str(D),'-I'+str(U.parent/'src'),'-I'+str(U/'vulkan-headers/include'),T/'dispatch.cpp',O/'session.o','-o',O/'dispatch'],'dispatch-build')
for operation in ['shader','graphics','compute']:
 for mode in ['success','oom','abort']:
  root=Path(tempfile.mkdtemp(prefix=operation+'-'+mode+'-',dir=O));p=subprocess.run([str(O/'dispatch'),str(root),mode,operation],cwd=root,capture_output=True,text=True,timeout=10)
  text=next(root.rglob('emergency.log')).read_text();before=[l for l in text.splitlines() if l.startswith('MEM ') and 'phase=before' in l];after=[l for l in text.splitlines() if l.startswith('MEM ') and 'phase=after' in l]
  assert len(before)==1
  if mode=='abort':assert p.returncode!=0 and not after
  else:assert p.returncode==0 and len(after)==1
  (E/(operation+'-'+mode+'-memory.log')).write_text(text)
print('PASS shared shader/graphics/compute dispatch success/OOM/abort')
