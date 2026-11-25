from pathlib import Path
import subprocess,json,sys,resource
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';o=Path(sys.argv[1]);o.mkdir(exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
def run(cmd,label,expected=0):
 if str(cmd[0]).endswith('qemu-aarch64-static'):
  for p in Path('/proc').iterdir():
   if p.name.isdigit():
    try:a=(p/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in a,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,q.stdout+q.stderr
(o/'baseline.c').write_bytes(subprocess.check_output(['git','-C',str(r),'show','07d4d3e2:runtime/switch/source/lift_hle_io.c']))
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 flags=['-static','-O2','-g','-pthread','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-DME1_IO_NO_MAILBOX','-I'+str(s)]
 exe=o/(arch+'-routes');run([cc,*flags,r/'tests/t50_io_publication/contract.c',r/'tests/t50_io_publication/cases.c',s/'lift_hle_io.c',s/'lift_sync.c','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_cond_wait','-Wl,--wrap=me1_swkbd_open','-o',exe],arch+'-routes-build')
 for rep in range(3):run([*launch,exe],arch+'-routes-'+str(rep))
 # One-change negative: returning the no-output result before older publications must fail.
 source=(s/'lift_hle_io.c').read_text();assert 'else io_wait_published(fence);' in source
 (o/'unfenced.c').write_text(source.replace('else io_wait_published(fence);','else (void)fence;',1))
 negative=o/(arch+'-unfenced');run([cc,*flags,r/'tests/t50_io_publication/contract.c',r/'tests/t50_io_publication/cases.c',o/'unfenced.c',s/'lift_sync.c','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_cond_wait','-Wl,--wrap=me1_swkbd_open','-o',negative],arch+'-unfenced-build');run([*launch,negative],arch+'-unfenced',-6)
 # Separate one-change negative: allow non-output preparation to read before prior output commits.
 source=(s/'lift_hle_io.c').read_text();before='io_state_lock();int r=io_hle_locked';assert before in source
 (o/'stale-input.c').write_text(source.replace(before,'lift_mutex_lock(&io_lock);int r=io_hle_locked',1))
 negative=o/(arch+'-stale-input');run([cc,*flags,r/'tests/t50_io_publication/contract.c',r/'tests/t50_io_publication/cases.c',o/'stale-input.c',s/'lift_sync.c','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_cond_wait','-Wl,--wrap=me1_swkbd_open','-o',negative],arch+'-stale-input-build');run([*launch,negative],arch+'-stale-input',-6)
 for variant,source in [('baseline',o/'baseline.c'),('candidate',s/'lift_hle_io.c')]:
  exe=o/(arch+'-'+variant);run([cc,*flags,r/'runtime/host/test_io_hle.c',source,s/'overlay.c',s/'lift_sync.c',r/'tests/t50_io_publication/suite_provider.c','-o',exe],arch+'-'+variant+'-build');run([*launch,exe],arch+'-'+variant)
 assert (o/(arch+'-baseline.log')).read_bytes()==(o/(arch+'-candidate.log')).read_bytes();print(arch,'402 trace identical',flush=True)
