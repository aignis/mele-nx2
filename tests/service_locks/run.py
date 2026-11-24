#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess,json,resource,time
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--arch',choices=['host','aarch64','all'],default='all');p.add_argument('--wait-free',action='store_true');a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
r=Path(__file__).resolve().parents[2];src=r/'runtime/switch/source';out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);data=out/'data/dir';data.mkdir(parents=True);(data/'a.bin').write_bytes(b'A'*32);(data/'b.bin').write_bytes(b'B'*32)
# Compile the actual platform FD table and operation body, not a replacement model.
s=(src/'lift_nro_io.c').read_text();begin=s.index('extern FILE *lift_fopen_rb_nodir');end=s.index('/* ---------------------------------------------------------------- guest trace',begin);(out/'fd-fragment.inc').write_text(s[begin:end])
s=(r/'runtime/bare/libc_shims.c').read_text().lstrip('\ufeff').replace('extern uint8_t guest[];','extern uint8_t *guest;');start=s.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
for i in range(s.index('{',start),len(s)):
 if s[i]=='{':depth+=1
 elif s[i]=='}':
  depth-=1
  if not depth:end=i+1;break
s=s[:start]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *block){return host_sh_call(op,block);}\n'+s[end:]
s=subprocess.run(['sed','-f',str(r/'runtime/host/host_libc_patch.sed')],input=s,capture_output=True,text=True,check=True).stdout
s=s.replace('cntpct_el0','cntvct_el0');(out/'libc.c').write_text(s)
(out/'blobs.S').write_text('.section .rodata\n.global toc_blob_start,toc_blob_end,filelist_start,filelist_end\ntoc_blob_start:\ntoc_blob_end:\nfilelist_start:\n.ascii "dir/a.bin\\t32\\ndir/b.bin\\t32\\n"\n.byte 0\nfilelist_end:\n.section .note.GNU-stack,"",%progbits\n')
reports=[]
def execute(exe,arch,label,args=(),negative=False):
 run=(['qemu-aarch64-static','-cpu','max'] if arch=='aarch64' else [])+[str(exe)]+list(args)
 started=time.monotonic()
 p=subprocess.run(run,cwd=out,capture_output=True,text=True,timeout=120 if negative else 30);(out/(arch+'-'+label+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode in ((-6,134) if negative else (0,)),(arch,label,p.returncode,p.stdout,p.stderr)
 reports.append(dict(arch=arch,name=label,rc=p.returncode,expected='SIGABRT' if negative else 0,elapsed_seconds=time.monotonic()-started,watchdog_seconds=120 if negative else 30,run=run));print(arch,label,'PASS',p.returncode,flush=True)
for arch in (['host','aarch64'] if a.arch=='all' else [a.arch]):
 if arch=='aarch64':
  while subprocess.run(['pgrep','-x','qemu-aarch64-st'],stdout=subprocess.DEVNULL).returncode==0:
   if not a.wait_free:raise RuntimeError('QEMU_BUSY')
   time.sleep(3)
 cc='gcc' if arch=='host' else 'aarch64-linux-gnu-gcc';exe=out/(arch+'-services');cmd=[cc,'-O2','-g','-pthread','-fshort-wchar','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DME1_HOST_ROOT="'+str(out/'data')+'/"','-I'+str(src),'-I'+str(r/'runtime/bare'),'-I'+str(out),str(r/'tests/service_locks/contract.c'),str(out/'libc.c'),str(out/'blobs.S'),str(src/'lift_sync.c'),str(src/'lift_2c0.c'),str(src/'lift_fs_guard.c'),'-Wl,--wrap=fread,--wrap=fclose','-o',str(exe)]
 if arch=='aarch64':cmd+=['-static','-no-pie']
 p=subprocess.run(cmd,cwd=out,capture_output=True,text=True);(out/(arch+'-build.log')).write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError('BUILD '+str(out/(arch+'-build.log')))
 execute(exe,arch,'services')
 for name in ['scePthreadJoin','sceKernelWaitSema','scePthreadMutexLock','scePthreadCondWait','sceKernelWaitEventFlag','sceKernelUsleep','__cxa_guard_acquire']:
  execute(exe,arch,'held-'+name,[name],True)
 # Retained service state lock at yield: actual body, adversarial change only.
 text=(out/'libc.c').read_text();assert 'hle_service_yield(activation)' in text
 (out/'retained-service.c').write_text(text.replace('hle_service_yield(activation)','me1_yield()'))
 neg=out/(arch+'-retained-service');ncmd=[str(neg) if x==str(exe) else str(out/'retained-service.c') if x==str(out/'libc.c') else x for x in cmd]
 p=subprocess.run(ncmd,cwd=out,capture_output=True,text=True);(out/(arch+'-retained-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 execute(neg,arch,'retained-service',negative=True)
 fd=(out/'fd-fragment.inc').read_text();assert fd.count('lift_mutex_lock(&fd_lock);')==1 and fd.count('lift_mutex_unlock(&fd_lock);')==1
 (out/'unlocked-fd.inc').write_text(fd.replace('lift_mutex_lock(&fd_lock);','').replace('lift_mutex_unlock(&fd_lock);',''))
 neg=out/(arch+'-unlocked-fd');ncmd=[str(neg) if x==str(exe) else x for x in cmd]+['-DFD_FRAGMENT="'+str(out/'unlocked-fd.inc')+'"']
 p=subprocess.run(ncmd,cwd=out,capture_output=True,text=True);(out/(arch+'-unlocked-fd-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 execute(neg,arch,'unlocked-fd-lifetime',negative=True)
 threads=out/(arch+'-threads');tcmd=[cc,'-O2','-g','-pthread','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-I'+str(src),'-I'+str(r/'runtime/bare'),str(r/'tests/service_locks/threads_contract.c'),str(src/'lift_sync.c'),str(src/'lift_2c0.c'),str(r/'runtime/bare/guest_context.c'),'-o',str(threads)]
 if arch=='aarch64':tcmd+=['-static','-no-pie']
 p=subprocess.run(tcmd,cwd=out,capture_output=True,text=True);(out/(arch+'-threads-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 execute(threads,arch,'threads')
 for arg in ['join','wait','yield']:execute(threads,arch,'threads-held-'+arg,[arg],True)
 original=(src/'lift_threads.c').read_text();begin=original.index('int me1_current_slot(void)');first=original.index('{',begin);last=original.index('}',first)
 negative=original[:first+1]+'lift_mutex_lock(&thread_lock);int slot=g_current_idx;lift_mutex_unlock(&thread_lock);return slot;'+original[last:]
 (out/'locking-sampler.c').write_text(negative);neg=out/(arch+'-locking-sampler');ncmd=[str(neg) if x==str(threads) else x for x in tcmd]+['-DTHREADS_SOURCE="'+str(out/'locking-sampler.c')+'"']
 p=subprocess.run(ncmd,cwd=out,capture_output=True,text=True);(out/(arch+'-locking-sampler-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 execute(neg,arch,'locking-sampler',negative=True)
(out/'results.json').write_text(json.dumps(reports,indent=2)+'\n')
