from pathlib import Path
import subprocess,json,re,tempfile,fcntl,os,resource
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t272';E=T/'evidence';S=R/'runtime/switch/source';D=R/'renderer/switch_videocore/diagnostics';U=Path('/home/icasula/e3-t5-f952-20261123/upstream/externals')
s=(O/'library-final/overlay/src/video_core/renderer_vulkan/vk_master_semaphore.cpp').read_text();body=re.search(r'void MasterSemaphore::Refresh\(\) \{.*?\n}',s,re.S)[0];(O/'boot.cpp').write_text((T/'boot.cpp').read_text().replace('// REFRESH_BODY',body))
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);(E/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-1500:])
rows=[];build=os.environ.get('T272_BUILD','00000000000000000000000000000272')
for arch in ['pc','arm']:
 cc='gcc' if arch=='pc' else 'aarch64-linux-gnu-gcc';tool='/home/icasula/e2-t238-toolchain';cxx='g++' if arch=='pc' else tool+'/usr/bin/aarch64-linux-gnu-g++-13'
 extra=[] if arch=='pc' else ['-B/usr/aarch64-linux-gnu/lib/','-L/usr/aarch64-linux-gnu/lib','-B/usr/aarch64-linux-gnu/bin/','-I/usr/aarch64-linux-gnu/include','-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-I'+tool+'/usr/aarch64-linux-gnu/include/c++/13','-I'+tool+'/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu','-L'+tool+'/usr/aarch64-linux-gnu/lib']
 run([cc,'-O2','-c',S/'lift_session.c','-o',O/(arch+'-session.o')],arch+'-session')
 for enabled in [1,0]:
  exe=O/(arch+'-stages-'+str(enabled));run([cxx,*extra,'-std=c++20','-O2','-static','-pthread','-DT249_OOM_RETRY='+str(enabled),'-I'+str(D),'-I'+str(S),'-I'+str(U/'vma/include'),'-I'+str(U/'vulkan-headers/include'),O/'boot.cpp',D/'t196_buffer_diag.cpp',O/(arch+'-session.o'),'-o',exe],arch+'-build-'+str(enabled))
  lock=None
  if arch=='arm':
   lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   p=subprocess.run(['pgrep','-af','qemu'],capture_output=True,text=True);assert p.returncode==1,p.stdout
  for mode in (['success','flush_lost','pop_lost','no_scheduler','callback','nested'] if enabled else ['disabled']):
   root=Path(tempfile.mkdtemp(prefix=arch+'-'+mode+'-',dir=O));cmd=[str(exe),str(root),build,mode,'unused']
   if arch=='arm':cmd=['qemu-aarch64-static','-cpu','max',*cmd]
   proc=subprocess.run(cmd,cwd=root,text=True,capture_output=True,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)),timeout=10)
   log=next(root.rglob('t272-stages.log'));text=log.read_text();records=[dict(re.findall(r'(\w+)=(\S+)',l)) for l in text.splitlines()];stages=[x['stage'] for x in records]
   assert all(x['build']==build for x in records)
   expected=['begin','m1_enter','before_flush','refresh_result','after_flush','before_wait','after_wait','before_pop','refresh_result','after_pop','before_retry','after_retry','m1_exit']
   if mode=='success':assert proc.returncode==0 and stages==expected,stages
   elif mode in ['flush_lost','pop_lost']:
    assert proc.returncode!=0 and stages==expected[:4 if mode=='flush_lost' else 9],stages
    assert records[-1]['result']=='-4' and records[-1]['reason']==('Scheduler::SubmitExecution' if mode=='flush_lost' else 'Scheduler::PopPendingOperations')
    assert int(records[-1]['caller_pc'],16)!=0 and int(records[-1]['anchor_pc'],16)!=0
   else:assert proc.returncode==0 and stages==['begin','m1_enter','m1_skip'] and records[-1]['reason']==mode,(mode,stages)
   (E/(arch+'-'+mode+'-stages.log')).write_text(text)
   rows.append(dict(architecture=arch,mode=mode,returncode=proc.returncode,last_stage=records[-1],path=str(log)))
  if lock:fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
(E/'stage-tests.json').write_text(json.dumps(dict(status='PASS',build=build,scope='production M1 helper, durable writer and emitted Refresh body; injected allocation/scheduler/Vulkan return values; no Horizon or real device loss',cases=rows),indent=2))
print('PASS PC/AArch64 success, durable abort stages and omission reasons')
