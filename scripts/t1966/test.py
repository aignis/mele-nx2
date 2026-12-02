import os
from pathlib import Path
import subprocess,json,hashlib,sys
W=Path('/mnt/v/masseffect/wt-e1-native-compose');R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');T=Path('/tmp/me1-build/t1966');D=W/'scripts/t1966';C=sys.argv[1];m=json.loads((O/'manifest.json').read_text());binary_sha=m['binary']['sha256'];O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
for p in D.iterdir():
 if p.suffix in [".c",".h"]:assert p.read_bytes()==subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1966/'+p.name]),p
cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g',str(D/'test.c'),'-o',str(T/'test')];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(T/'test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(O/'test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,binary_sha256=binary_sha,command=cmd))+'\n')
m=json.loads((O/'manifest.json').read_text());core=R/'out/t1931-thor133/objects/lift_heap_core.o';assert hashlib.sha256(core.read_bytes()).hexdigest()=='db44ef89e45f9a58d7fcf8f785dce3683ed0962cc576fc435017561de92ca5bf'
wraps=['lift_heap_free','lift_heap_malloc','lift_heap_calloc','lift_heap_memalign','lift_heap_realloc','lift_heap_dispatch','lift_fast_heap_malloc','lift_fast_heap_calloc','lift_fast_heap_realloc']
cmd=['aarch64-linux-gnu-gcc','-static','-pthread','-O1','-g','-ffixed-x26','-ffixed-x28',str(D/'heap_test.c'),str(O/'heap_probe.o'),str(O/'lift_heap.o'),str(O/'task_probe.o'),str(core),'-o',str(T/'heap_test')]+['-Wl,--wrap='+x for x in wraps];subprocess.run(cmd,check=True)
p=subprocess.run(['qemu-aarch64-static',str(T/'heap_test')],cwd=T,capture_output=True,text=True,timeout=30);(O/'heap-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
cuts=[]
for line in p.stdout.splitlines():
 if line.startswith('T1964_CUT '):
  x=dict(t.split('=',1) for t in line.split()[1:]);cuts.append(x)
  assert int(x['credit'])-int(x['debit'])==int(x['live']),x
  assert int(x['block_add'])-int(x['block_del'])==int(x['blocks']),x
by={x['phase']:x for x in cuts};assert int(by['moved']['moves'])==1;assert by['failed_preserved']['live']==by['shrink']['live'];assert int(by['bad_free']['bad_free'])>0;assert int(by['final']['live'])==int(by['final']['blocks'])==0;assert int(by['final']['alloc'])==int(by['final']['free'])
(O/'heap-test.json').write_text(json.dumps(dict(status='PASS_QEMU',commit=C,binary_sha256=binary_sha,command=cmd,cuts=cuts,coverage=['real provider lock','HLE malloc/free','fast malloc/free/calloc/realloc','moved realloc preserves payload','in-place shrink','failed realloc keeps original','zero-size realloc keeps block (original semantics)','bad free','byte and block balances at every cut','HEAP_STATS remains off']),indent=2)+'\n');print('PASS_QEMU_TRAPS_AND_REAL_HEAP_BALANCE')

tracks=[];owner_rows=[]
for line in p.stdout.splitlines():
 if line.startswith('T1964_TRACK '):
  x=dict(t.split('=',1) for t in line.split()[1:]);tracks.append(x)
  assert x['live']==x['heap_live']==x['scanned_live'],x
  assert x['blocks']==x['heap_blocks']==x['scanned_blocks'],x
  for k in ['missing_free','overflow','duplicate','group_lost','unknown_caller']:assert int(x[k])==0,x
 elif line.startswith('T1964_OWNER '):owner_rows.append(dict(t.split('=',1) for t in line.split()[1:]))
for x in tracks:
 rows=[r for r in owner_rows if r['phase']==x['phase']]
 assert sum(int(r['live']) for r in rows)==int(x['live'])
 assert sum(int(r['blocks']) for r in rows)==int(x['blocks'])
 assert all(r['caller']==('0xabcdef' if x['phase']=='checked_wrapper_parent' else '0x123456') for r in rows)
assert {r['route'] for r in owner_rows}>={'1','2','3','4'}
assert any(r['phase']=='moved' and r['n']=='4096' and r['route']=='4' for r in owner_rows)
assert not any(r['phase']=='moved' and r['route']=='1' for r in owner_rows)
(O/'owner-test.json').write_text(json.dumps(dict(status='PASS_QEMU_LIVE_OWNERS',commit=C,tracks=tracks,rows=owner_rows),indent=2)+'\n')
print('PASS_QEMU_LIVE_OWNERS')
