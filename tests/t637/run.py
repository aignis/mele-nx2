#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,resource,re,hashlib,tempfile,sys
r=Path(__file__).resolve().parents[2];test=Path(__file__).parent;base=r/'out/t637/test-runs';base.mkdir(parents=True,exist_ok=True);out=Path(tempfile.mkdtemp(prefix='abort-',dir=base));print('EVIDENCE',out,flush=True)
resource.setrlimit(resource.RLIMIT_CORE,(0,0));src=r/'runtime/switch/source';commands=[];results=[]
def run(cmd,**kwargs):
 commands.append(list(map(str,cmd)));p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,**kwargs)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 return p
for arch,cc,prefix in [('host','cc',[]),('aarch64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','max'])]:
 b=out/arch;b.mkdir(exist_ok=True)
 flags=['-O2','-g','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-fno-omit-frame-pointer','-fno-optimize-sibling-calls','-pthread','-I'+str(test),'-I'+str(src)]
 for name in ['lift_session','lift_log_paths','crash_report']:
  defines=[] if name=='lift_session' else ['-D__SWITCH__']
  run([cc,*flags,*defines,'-c',src/(name+'.c'),'-o',b/(name+'.o')])
 exe=b/'abort-fixture'
 run([cc,*flags,'-static','-no-pie',test/'fixture.c',*[b/(n+'.o') for n in ['lift_session','lift_log_paths','crash_report']],'-Wl,--gc-sections,--wrap=write,--wrap=malloc,--wrap=calloc,--wrap=realloc','-o',exe])
 for mode in ['direct','thread','reentry','prior','queryfail','tidfail']:
  root=b/mode
  if root.exists():raise RuntimeError('Use a fresh evidence output: '+str(root))
  root.mkdir();p=subprocess.run([*prefix,str(exe),mode,str(root)],capture_output=True,text=True,timeout=10)
  (b/(mode+'.stderr')).write_text(p.stderr)
  assert p.returncode in [-6,134],(arch,mode,p.returncode,p.stderr)
  assert p.stderr.count('REAL_ABORT')==1
  logs=list(root.glob('*/*/emergency.log'));assert len(logs)==1
  text=logs[0].read_text();assert 'LIFT_ABORT schema=1 build=6ce8e394edf46e624df8f7c986215b3c run=00000000000000010000000000000002' in text
  assert text.count('LIFT_ABORT schema=1')==1
  if mode!='reentry':
   tid=int(re.search(r'LIFT_ABORT thread_id=(0x[0-9a-f]+)',text)[1],16);main_tid=int(re.search(r'MAIN_TID=(\d+)',p.stdout)[1])
   assert (tid!=main_tid) if mode=='thread' else (tid==main_tid)
  if mode=='reentry':assert 'context_end=1' not in text
  else:
   assert 'context_end=1' in text and 'operation=abort result_available=0' in text
   assert 'stack_scan=skipped' in text
   if mode=='prior':assert text.index('operation=original_assert result_available=1 result=123')<text.index('LIFT_ABORT schema=1')
   if mode=='queryfail':assert 'query_rc=0x63' in text and 'text_base=0x0 text_end=0x0' in text
   if mode=='tidfail':assert 'tid_rc=0x58' in text
   assert ('gpr_valid=0x1' if arch=='aarch64' else 'gpr_valid=0x0') in text
   caller=int(re.search(r'caller_raw=(0x[0-9a-f]+)',text)[1],16)
   anchor=int(re.search(r'anchor_pc=(0x[0-9a-f]+)',text)[1],16)
   tool='aarch64-linux-gnu-addr2line' if arch=='aarch64' else 'addr2line'
   sym=run([tool,'-e',exe,'-f','-C',hex(caller-4 if arch=='aarch64' else caller-1),hex(anchor)]).stdout
   assert 'abort_site' in sym and '__wrap_abort' in sym,sym
   (b/(mode+'.symbols')).write_text(sym)
   symbolizer=[sys.executable,str(test/'symbolize.py'),'--elf',str(exe),'--elf-sha256',hashlib.sha256(exe.read_bytes()).hexdigest(),'--log',str(logs[0]),'--tool-prefix',('aarch64-linux-gnu-' if arch=='aarch64' else '')]
   report=json.loads(run(symbolizer).stdout);assert 'abort_site' in report['symbolization'];(b/(mode+'.symbolization.json')).write_text(json.dumps(report,indent=2)+'\n')
   bad=symbolizer.copy();bad[bad.index('--elf-sha256')+1]='0'*64
   assert subprocess.run(bad,capture_output=True).returncode!=0
   if arch=='aarch64':
    assert 'LIFT_ABORT x0x0: 0x637 0x55 ' in text
    assert re.search(r'LIFT_ABORT x0x8: 0x[0-9a-f]+ 0x99 ',text)
    assert 'LIFT_ABORT x0x1c: 0x128 ' in text
  results.append(dict(arch=arch,mode=mode,status='PASS',returncode=p.returncode,emergency=str(logs[0]),fixture_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
  print(arch,mode,'PASS',flush=True)
(out/'abort-tests.json').write_text(json.dumps(results,indent=2)+'\n');(out/'abort-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
