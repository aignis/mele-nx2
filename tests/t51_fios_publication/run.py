from pathlib import Path
import subprocess,json,sys,resource,hashlib,os
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);sys.path.insert(0,str(r/'tests/t51_fios_publication'));from prepare import generate,fixtures_at
resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
def run(cmd,label,expected=0):
 if str(cmd[0]).endswith('qemu-aarch64-static'):
  for p in Path('/proc').iterdir():
   if p.name.isdigit():
    try:a=(p/'cmdline').read_bytes().split(b'\0')[0]
    except OSError:continue
    assert b'qemu-aarch64' not in a,'QEMU occupied'
 q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),rc=q.returncode,expected=expected));(o/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,q.stdout+q.stderr
fixtures=fixtures_at(o)
(o/'candidate.c').write_text(generate(r,(r/'runtime/bare/libc_shims.c').read_text()));(o/'baseline.c').write_text(generate(r,subprocess.check_output(['git','-C',str(r),'show','a3910c58:runtime/bare/libc_shims.c']).decode()))
ids=['read','pread','read-large','read-partial','pread-partial','read-memory','read-zero','read-eof','read-seek-error','read-error','patch-match','patch-short','open','open-missing','open-alias','stat-file','stat-dir','stat-missing','dir-open','dir-open-async','dir-open-small','dir-open-small-async','dir-read','dir-invalid','dir-eof']
for arch,cc,launch in [('host','gcc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 flags=['-O2','-g','-pthread','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-DME1_HOST_ROOT="'+str(fixtures)+'/"']
 for variant in ['candidate','baseline']:
  obj=o/(arch+'-'+variant+'.o');run([cc,*flags,'-DLIFT_GUEST_STORE_LEASE','-Dguest=t51_guest','-Dmalloc=t51_malloc','-Dfree=t51_free','-c',o/(variant+'.c'),'-o',obj],arch+'-'+variant+'-object')
  exe=o/(arch+'-'+variant);run([cc,*flags,*(['-DT51_BASELINE'] if variant=='baseline' else []),'-static',r/'tests/t51_fios_publication/contract.c',r/'tests/t51_fios_publication/cases.c',r/'tests/t51_fios_publication/support.c',o/'blobs.S',r/'runtime/switch/source/lift_sync.c',obj,'-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_cond_wait','-o',exe],arch+'-'+variant+'-link')
  if variant=='candidate':
   for case in ids+['ordered','read-alloc-error']:run([*launch,exe,case],arch+'-'+case)
   for mode in ['zero','max']:run([*launch,exe,'read-large',mode],arch+'-'+mode,77)
   raw=(o/'candidate.c').read_text();needle='FiosPublication p={0};fios_state_lock();';assert needle in raw
   bad=o/'ungated.c';bad.write_text(raw.replace(needle,'FiosPublication p={0};lift_mutex_lock(&fios_lock);',1))
   objbad=o/(arch+'-ungated.o');run([cc,*flags,'-DLIFT_GUEST_STORE_LEASE','-Dguest=t51_guest','-Dmalloc=t51_malloc','-Dfree=t51_free','-c',bad,'-o',objbad],arch+'-ungated-object')
   badexe=o/(arch+'-ungated');run([cc,*flags,'-static',r/'tests/t51_fios_publication/contract.c',r/'tests/t51_fios_publication/cases.c',r/'tests/t51_fios_publication/support.c',o/'blobs.S',r/'runtime/switch/source/lift_sync.c',objbad,'-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_cond_wait','-o',badexe],arch+'-ungated-link');run([*launch,badexe,'ordered'],arch+'-ungated',-6)

  else:
   for case in ids:run([*launch,exe,case],arch+'-baseline-'+case)
 for case in ids:
  assert (o/(arch+'-'+case+'.log')).read_bytes()==(o/(arch+'-baseline-'+case+'.log')).read_bytes(),case
 print(arch,'FIOS_BASELINE_TRACES_IDENTICAL',flush=True)
