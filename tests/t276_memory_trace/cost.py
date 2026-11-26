from pathlib import Path
import subprocess,tempfile,json,re,os,time,statistics
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence';S=R/'runtime/switch/source';D=R/'renderer/switch_videocore/diagnostics';U=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')
s=Path('/home/icasula/e2-t261-nro26/out/t261/bank/sequence.cpp').read_text().replace('#define VMA_IMPLEMENTATION','')
s=s.replace('#include "m2_buffer_allocation.h"','#include "m2_buffer_allocation.h"\n#include "t276_memory_scope.h"\n#include "t196_buffer_diag.h"\n#include "lift_session.h"')
s=s.replace(' VkResult Create(){',' VkResult Create(){\n  T276::Scope logical("UniqueBuffer.bank",bytes);')
s=s.replace('  return result;','  logical.End(result);return result;',1)
s=s.replace('functions.vkAllocateMemory=Allocate;','functions.vkAllocateMemory=t196_wrap_allocate(Allocate);')
s=s.replace('int main(int argc,char**argv){','int main(int argc,char**argv){\n const char* root=getenv("TRACE_ROOT");if(root){assert(lift_session_reserve(root,"00000000000000000000000000000276",1,2));t196_init();}')
(O/'cost.cpp').write_text(s)
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
flags=['-std=c++20','-O2','-pthread','-DM2_ENABLED=1','-DT249_OOM_RETRY=1','-DT209_ADAPTIVE_GROWTH=1','-I'+str(S),'-I'+str(D),'-I'+str(U/'vma/include'),'-I'+str(U/'vulkan-headers/include')]
run(['g++',*flags,O/'cost.cpp',O/'vma.cpp',D/'t276_vma_trace.cpp',D/'t196_buffer_diag.cpp',O/'session.o','-Wl,--wrap=vmaCreateBuffer,--wrap=vmaCreateImage','-lvulkan','-o',O/'cost'],'cost-build')
rows=[];env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
for enabled in [0,1]:
 for repeat in range(3):
  root=Path(tempfile.mkdtemp(prefix='cost-'+str(enabled)+'-',dir=O));e=env.copy();e.pop('TRACE_ROOT',None)
  if enabled:e['TRACE_ROOT']=str(root)
  t=time.monotonic_ns();p=subprocess.run([str(O/'cost'),'160','8','32768','268435456','1','0'],env=e,capture_output=True,text=True,timeout=60);wall=time.monotonic_ns()-t
  assert p.returncode==0,p.stderr[-1500:];(E/('cost-'+str(enabled)+'-'+str(repeat)+'.log')).write_text(p.stdout+p.stderr)
  result=dict((k,int(v)) for k,v in re.findall(r'(\w+)=(-?\d+)',next(x for x in p.stdout.splitlines() if x.startswith('RESULT '))))
  assert result['contents']==1 and result['failed_step']==-1
  result['driver_calls']=int(re.search(r'DRIVER calls=(\d+)',p.stdout)[1])
  marks=0;size=0
  if enabled:
   f=next(root.rglob('emergency.log'));size=f.stat().st_size;marks=sum(x.startswith('MEM') for x in f.read_text().splitlines())
  rows.append(dict(enabled=enabled,repeat=repeat,wall_ns=wall,result=result,marks=marks,trace_bytes=size))
keys=['peak','reserves','fusions','copied','anticipation','pressured','failed_step','contents','driver_calls']
assert all([row['result'][k] for k in keys]==[rows[0]['result'][k] for k in keys] for row in rows)
med={str(k):int(statistics.median(x['wall_ns'] for x in rows if x['enabled']==k)) for k in [0,1]}
(E/'representative-cost.json').write_text(json.dumps(dict(scope='160-step native lavapipe GPU copy/fill/overlap/revisit sequence shared with T261; production VMA/driver writer active vs inactive, three repetitions. Not guest replay/menu FPS; CPU malloc marking excluded from this GPU cost figure.',median_wall_ns=med,ratio=med['1']/med['0'],runs=rows),indent=2))
print('COST',med,'ratio',med['1']/med['0'])
# Guest allocation behavior with hooks, including normal/realloc/alignment and OOM.
run(['gcc','-O2','-I'+str(S),T/'heap.c',S/'lift_heap_core.c',O/'session.o','-o',O/'heap'],'heap-build')
root=Path(tempfile.mkdtemp(prefix='heap-',dir=O));run([O/'heap',root],'heap-run')
(E/'heap-memory.log').write_bytes(next(root.rglob('emergency.log')).read_bytes())
print('PASS guest heap allocation invariants')
