from pathlib import Path
import subprocess,json,sys,resource,hashlib
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);s=r/'runtime/switch/source';resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
def run(cmd,label,expected=0):
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(label=label,command=list(map(str,cmd)),expected=expected,rc=q.returncode));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,q.stdout+q.stderr
old=subprocess.check_output(['git','-C',str(r),'show','93cc3eb6:runtime/switch/source/lift_hle_io.c']);(o/'baseline.c').write_bytes(old)
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 flags=['-static','-O2','-g','-pthread','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-DME1_IO_NO_MAILBOX','-I'+str(s)]
 exe=o/(arch+'-publication');run([cc,*flags,r/'tests/t44_pad_publication/contract.c',s/'lift_hle_io.c',s/'lift_sync.c','-Wl,--wrap=pthread_mutex_lock','-o',exe],arch+'-contract-build')
 for n in range(3):run([*launch,exe],arch+'-order-'+str(n))
 for mode in ['zero','max']:run([*launch,exe,mode],arch+'-'+mode,77)
 # Existing complete I/O suite, including native/internal IME masking and error precedence.
 for variant,source,extra in [('baseline',o/'baseline.c',[]),('candidate',s/'lift_hle_io.c',[r/'tests/t44_pad_publication/suite_provider.c'])]:
  exe=o/(arch+'-io-'+variant);run([cc,*flags,r/'runtime/host/test_io_hle.c',source,s/'overlay.c',s/'lift_sync.c',*extra,'-o',exe],arch+'-io-'+variant+'-build');run([*launch,exe],arch+'-io-'+variant)
 assert (o/(arch+'-io-baseline.log')).read_bytes()==(o/(arch+'-io-candidate.log')).read_bytes()
 print(arch,'BASELINE_IO_TRACE_IDENTICAL',flush=True)
