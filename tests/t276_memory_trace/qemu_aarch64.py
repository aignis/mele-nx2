"""T279: python3 tests/t276_memory_trace/qemu_aarch64.py"""
from pathlib import Path
import subprocess,json,hashlib,os,re,fcntl,tempfile,signal,time
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent
E=T/'evidence/aarch64';E.mkdir(exist_ok=True)
O=Path(tempfile.mkdtemp(prefix='t279-',dir=R/'out'))
S=R/'runtime/switch/source';C='/usr/bin/aarch64-linux-gnu-gcc';Q='/usr/bin/qemu-aarch64-static'
BASE='72281b9ddb1745972ea09b3ff3291bbe659bf503'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=[S/n for n in ['lift_session.c','lift_session.h','lift_memory_trace.h','lift_memory_alloc.c','lift_memory_file.c']]+[T/n for n in ['writer.c','cpu_calls.c','fake_fs.c','fake/switch.h']]
provenance={}
for p in inputs:
 rel=str(p.relative_to(R));original=subprocess.check_output(['git','-C',str(R),'show',BASE+':'+rel]);assert hashlib.sha256(original).hexdigest()==sha(p),rel
 provenance[rel]=sha(p)
commands=[]
def cmd(args,name):
 args=list(map(str,args));commands.append(args);p=subprocess.run(args,capture_output=True,text=True,timeout=60)
 (E/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr)
cmd([C,'--version'],'compiler-version');cmd([Q,'--version'],'qemu-version')
cmd([C,'-O2','-c',S/'lift_session.c','-o',O/'session.o'],'session-build')
cmd([C,'-O2','-D__real_malloc=t276_test_malloc','-c',S/'lift_memory_alloc.c','-o',O/'wrap.o'],'wrapper-build')
cmd([C,'-static','-O2','-I'+str(S),T/'writer.c',O/'session.o','-o',O/'writer'],'writer-build')
cmd([C,'-static','-O2','-I'+str(S),T/'cpu_calls.c',O/'wrap.o',O/'session.o','-o',O/'cpu'],'cpu-build')
for name in ['lift_session','lift_memory_file']:
 cmd([C,'-O2','-D__SWITCH__','-I'+str(T/'fake'),'-c',S/(name+'.c'),'-o',O/(name+'.o')],name+'-mock-build')
cmd([C,'-static','-O2','-I'+str(S),'-I'+str(T/'fake'),T/'cpu_calls.c',T/'fake_fs.c',O/'wrap.o',O/'lift_session.o',O/'lift_memory_file.o','-o',O/'platform'],'platform-build')
lock=Path('/home/icasula/qemu-bank.lock')
with lock.open('r+') as f:
 fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);previous=json.load(f);assert previous.get('owner') is None,previous
 running=subprocess.check_output(['ps','-eo','comm='],text=True);assert not any(x.startswith('qemu-') for x in running.splitlines())
 def state(x):f.seek(0);json.dump(x,f);f.truncate();f.flush();os.fsync(f.fileno())
 reservation=dict(owner='E2 T279',pid=os.getpid(),exclusive=True,previous=previous,acquired_unix=time.time(),coordination='Shared E1 reservation released; exclusive flock and no live QEMU before acquisition')
 state(reservation);(E/'reservation.json').write_text(json.dumps(reservation,indent=2))
 rows=[]
 try:
  for target in ['writer','cpu','platform']:
   cmd(['file',O/target],target+'-elf')
   for mode in ['success','oom','abort']:
    d=O/(target+'-'+mode);d.mkdir();args=[Q,str(O/target),str(d),mode];commands.append(args)
    p=subprocess.run(args,cwd=d,capture_output=True,text=True,timeout=30)
    (E/(target+'-'+mode+'-process.log')).write_text(p.stdout+p.stderr)
    text=next(d.rglob('t276-memory.log' if target=='platform' else 'emergency.log')).read_text()
    (E/(target+'-'+mode+'-memory.log')).write_text(text)
    events=[dict(re.findall(r'(\w+)=(\S+)',l)) for l in text.splitlines() if l.startswith('MEM ')]
    before=[e for e in events if e['phase']=='before'];after=[e for e in events if e['phase']=='after'];assert before
    if mode=='abort':assert p.returncode==-signal.SIGABRT and len(before)==1 and not after
    else:
     assert p.returncode==0 and len(before)==len(after)
     result=next(e for e in after if e['id']==before[0]['id']);assert (int(result['result'])<0)==(mode=='oom')
    rows.append(dict(target=target,mode=mode,returncode=p.returncode,before=len(before),after=len(after),binary_sha256=sha(O/target)))
 finally:
  released=dict(owner=None,status='released',previous_owner='E2 T279',pid=None,exclusive=False,released_unix=time.time());state(released);(E/'release.json').write_text(json.dumps(released,indent=2))
m=json.loads((R/'dist/28-ME1-27-memory-attempts.delivery.json').read_text())
for key in ['nro','elf']:assert sha(m[key]['path'])==m[key]['sha256']
(E/'commands.json').write_text(json.dumps(commands,indent=2))
(E/'result.json').write_text(json.dumps(dict(status='PASS',composition_commit=BASE,inputs=provenance,cases=rows,nro=m['nro'],elf=m['elf'],reproduce='python3 tests/t276_memory_trace/qemu_aarch64.py',scope='Linux AArch64 static executables under QEMU user mode. Exact candidate sources; CPU malloc injection and Switch FsFile backend with Linux mock service. Writer OOM uses impossible allocation. No Horizon boot, real FS service, GPU execution or menu FPS claim; GPU routes retain native T276 bank evidence.'),indent=2))
print('PASS 9/9 Linux AArch64 cases; NRO/ELF unchanged')
