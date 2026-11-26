from pathlib import Path
import subprocess,json,os,re,sys,tempfile
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t261/bank';O.mkdir(exist_ok='--resume-bounded' in sys.argv);E=T/'evidence';U=Path('/home/icasula/e3-t5-f952-20261123/upstream');V=R/'out/t261/library/overlay/src/video_core'
def run(c,n,env=None):
 p=subprocess.run(list(map(str,c)),text=True,capture_output=True,env=env,timeout=90);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.returncode,p.stdout[-1000:],p.stderr[-1000:]);return p.stdout
flags=['-std=c++20','-O2','-pthread','-I'+str(R/'renderer/switch_videocore/diagnostics'),'-I'+str(R/'runtime/switch/source'),'-I'+str(U/'externals/vma/include'),'-I'+str(U/'externals/vulkan-headers/include')]
run(['gcc','-O2','-c',R/'runtime/switch/source/lift_session.c','-o',O/'session.o'],'session')
resolve=re.search(r'BufferCache::OverlapResult BufferCache::ResolveOverlaps.*?\n}',(V/'buffer_cache/buffer_cache.cpp').read_text(),re.S)[0]
(O/'sequence.cpp').write_text((T/'sequence.cpp').read_text().replace('// RESOLVE_BODY',resolve))
sched=(V/'renderer_vulkan/vk_scheduler.cpp').read_text();cache=(V/'buffer_cache/buffer_cache.cpp').read_text()
pop=re.search(r'void Scheduler::PopPendingOperations\(\) \{.*?\n}',sched,re.S)[0];delete=re.search(r'void BufferCache::DeleteBuffer\(BufferId buffer_id\) \{.*?\n}',cache,re.S)[0]
(O/'bounded.cpp').write_text((T/'bounded.cpp').read_text().replace('// POP_BODY',pop).replace('// DELETE_BODY',delete))
variants={19:(0,0,0),21:(1,0,0),24:(0,1,0),25:(0,0,1),26:(1,1,1)}
for n,(growth,m1,m2) in variants.items():
 defines=['-DT209_ADAPTIVE_GROWTH='+str(growth),'-DT249_OOM_RETRY='+str(m1),'-DM2_ENABLED='+str(m2)]
 for kind in (['bounded'] if '--resume-bounded' in sys.argv and n in [24,26] else [] if '--resume-bounded' in sys.argv else ['sequence','bounded'] if n in [24,26] else ['sequence']):
  run(['g++',*flags,*defines,O/(kind+'.cpp'),R/'renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp',O/'session.o','-lvulkan','-o',O/(kind+str(n))],kind+'-compile'+str(n))
env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
M=1048576;cases={'burst':(1,8,32768,64*M,1,0),'stream':(160,8,32768,256*M,1,0),'return':(160,8,32768,256*M,1,1),'constrained':(160,8,32768,64*M,1,0),'budget':(1,8,32768,M,1,0)}
if '--resume-bounded' not in sys.argv:
 result={}
 for name,args in cases.items():
  result[name]={}
  for n in variants:
   rows=[]
   for repeat in range(3):
    out=run([O/('sequence'+str(n)),*map(str,args)],name+'-'+str(n)+'-'+str(repeat),env)
    row={k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',next(l for l in out.splitlines() if l.startswith('RESULT ')))};row.pop('elapsed_us');assert row['contents']==1
    row['driver_calls']=int(re.search(r'DRIVER calls=(\d+)',out)[1]);row['m1_attempts']=int(re.search(r'M1 attempts=(\d+)',out)[1]);rows.append(row)
   assert rows[0]==rows[1]==rows[2];result[name][str(n)]=rows[0]
 (E/'sequence-results.json').write_text(json.dumps(result,indent=2))
bounded={}
for n in [24,26]:
 bounded[str(n)]={}
 for mode in ['same_tick','blocked','young','callback','bound']:
  rows=[]
  for repeat in range(3):
   d=Path(tempfile.mkdtemp(prefix=str(n)+'-'+mode+'-'+str(repeat)+'-',dir=O))
   out=run([O/('bounded'+str(n)),d,'4',mode],d.name,env)
   trace=next(d.rglob('t8-buffer.log')).read_text();records=[dict(re.findall(r'(\w+)=(\S+)',l)) for l in trace.splitlines() if 'event=oom_retry' in l]
   row={k:v for k,v in re.findall(r'(\w+)=(\S+)',next(l for l in out.splitlines() if l.startswith('RESULT ')))};row['records']=records;row['vma']={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',next(l for l in out.splitlines() if l.startswith('VMA ')))};rows.append(row)
   assert row['contents']=='1' and row['errors']=='0'
   assert int(row['attempts'])<=1 and len(records)<=1
   if n==26 and mode!='callback':
    assert row['attempts']=='1' and len(records)==1
    assert row['vma']['raw_calls']<=4 and row['vma']['never_failures']>=1
   if mode=='blocked':assert row['result']=='-2' and records[0]['wait']=='2' and int(row['elapsed_ns'])<1500000000
  bounded[str(n)][mode]=rows
(E/'bounded-results.json').write_text(json.dumps(bounded,indent=2))
(E/'bank-status.json').write_text(json.dumps(dict(status='PASS',scope='native lavapipe Vulkan/VMA; emitted overlap/pop/delete and production helpers; no guest or NVK claim'),indent=2))
print('PASS sequence comparison and bounded interaction')
