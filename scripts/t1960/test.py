from pathlib import Path
import subprocess,json,hashlib,sys
W=Path('/mnt/v/masseffect/wt-e1-native-compose');R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1960-thor-console-load';T=Path('/tmp/me1-build/t1960');D=W/'scripts/t1960';C=sys.argv[1];O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
for p in D.iterdir():
 if p.suffix in [".c",".h"]:assert p.read_bytes()==subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1960/'+p.name]),p
cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g',str(D/'test.c'),'-o',str(T/'test')];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(T/'test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(O/'test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,command=cmd))+'\n')
m=json.loads((O/'manifest.json').read_text());core=R/'out/t1931-thor133/objects/lift_heap_core.o';assert hashlib.sha256(core.read_bytes()).hexdigest()=='db44ef89e45f9a58d7fcf8f785dce3683ed0962cc576fc435017561de92ca5bf'
wraps=['lift_heap_free','lift_heap_malloc','lift_heap_calloc','lift_heap_memalign','lift_heap_realloc','lift_heap_dispatch','lift_fast_heap_malloc','lift_fast_heap_calloc','lift_fast_heap_realloc']
cmd=['aarch64-linux-gnu-gcc','-static','-pthread','-O1','-g','-ffixed-x26','-ffixed-x28',str(D/'heap_test.c'),str(O/'heap_probe.o'),str(O/'lift_heap.o'),str(core),'-o',str(T/'heap_test')]+['-Wl,--wrap='+x for x in wraps];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(T/'heap_test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'heap-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
cuts=[]
for line in p.stdout.splitlines():
 if line.startswith('T1960_CUT '):
  x=dict(t.split('=',1) for t in line.split()[1:]);cuts.append(x)
  assert int(x['credit'])-int(x['debit'])==int(x['live']),x
  assert int(x['block_add'])-int(x['block_del'])==int(x['blocks']),x
by={x['phase']:x for x in cuts};assert int(by['moved']['moves'])==1;assert by['failed_preserved']['live']==by['shrink']['live'];assert int(by['bad_free']['bad_free'])>0;assert int(by['final']['live'])==int(by['final']['blocks'])==0;assert int(by['final']['alloc'])==int(by['final']['free'])
(O/'heap-test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,command=cmd,cuts=cuts,coverage=['real provider lock','HLE malloc/free','fast malloc/free/calloc/realloc','moved realloc preserves payload','in-place shrink','failed realloc keeps original','zero-size realloc keeps block (original semantics)','bad free','byte and block balances at every cut','HEAP_STATS remains off']),indent=2)+'\n');print('PASS_QEMU_TRAPS_AND_REAL_HEAP_BALANCE')
