from pathlib import Path
import subprocess,json,hashlib,statistics,random,platform,shutil
R=Path(__file__).resolve().parents[2];T=R/'scripts/t1571';V=R/'runtime/switch/source';E=Path('/home/icasula/e2-t1545-partial');B=R/'out/t1571';B.mkdir(parents=True,exist_ok=True)
O=Path('/mnt/v/masseffect/me1-sw2/out/130-vs127-dispatch-cost');O.mkdir(exist_ok=True)
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=180)
 assert p.returncode==0,(cmd,p.stderr[-2000:]);return p.stdout
refs=Path('/mnt/v/masseffect/me1-sw2/out')
inputs=[refs/'130-bounded-dispatch-prepared/receipt.json',refs/'127-jumptable-corpus-prepared/receipt.json',refs/'130-bounded-cpu/corpus-binding.json']
# Preserve fixed package references without opening one-line large JSON in console.
binding=json.loads(inputs[2].read_text());assert len(binding)==466
assert sum(x['certified'] for x in binding)==208110
commands=[];samples=[]
for scale,nn,nt,nr in [('minimal',0,1,1),('full_counts',5213,24863,208110)]:
 lines=['.section lift_safe_v2_row.fixture,"a",@progbits','.balign 8']
 for i in range(nr):lines += [f'.quad {0x1010+i*16},4096',' .quad target - .','.word 2,0x32500002']
 lines += ['.section lift_bounded_v2_tail.fixture,"a",@progbits','.balign 8']
 for i in range(nt):lines += [f'.quad 4096,{0x1008+i*16}','.quad target - .','.quad 0x32544c494154']
 lines += ['.section lift_bounded_v2_native.fixture,"a",@progbits','.balign 8']
 for i in range(nn):lines += ['.quad 0x32564954414e','.quad target - .']
 lines += ['.section .note.GNU-stack,"",@progbits'];meta=B/(scale+'.S');meta.write_text('\n'.join(lines)+'\n')
 exe=B/scale
 cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1','-I'+str(V),'-I'+str(E/'runtime/switch/source'),'-I'+str(E/'runtime/bare'),T/'bench.c',T/'fixture.S',meta,V/'lift_safe_dispatch.c',V/'partial-mode.c',V/'bounded_dispatch.c',V/'bounded_dispatch_guest.S',E/'runtime/bare/guest_context.c',E/'runtime/bare/guest_context.S','-Wl,-T,'+str(V/'safe_dispatch_metadata.ld'),'-Wl,-T,'+str(V/'bounded_dispatch_metadata.ld'),'-o',exe]
 run(cmd);commands.append(list(map(str,cmd)))
 (O/(scale+'.dis')).write_text(run(['aarch64-linux-gnu-objdump','-d',exe]))
 jobs=[(rep,mode) for rep in range(25) for mode in range(7)];random.Random(1571).shuffle(jobs)
 for rep,mode in jobs:
  n=1 if mode==6 else (1000 if scale=='full_counts' else 20000)
  ns=float(run(['qemu-aarch64-static',exe,mode,n]).strip())
  samples.append(dict(scale=scale,rep=rep,mode=mode,n=n,ns_per_operation=ns))
 print(scale,'complete',flush=True)
 (O/'samples.json').write_text(json.dumps(samples,indent=2))
names=['127_lookup_control','127_bridge_control','130_hook_plus_call_resolution','130_call_resolution','130_tail_resolution','130_local_resolution','130_first_reject_resolution']
summary=[]
for scale in ['minimal','full_counts']:
 for mode,name in enumerate(names):
  a=sorted(x['ns_per_operation'] for x in samples if x['scale']==scale and x['mode']==mode)
  summary.append(dict(scale=scale,mode=name,median_ns=statistics.median(a),min_ns=min(a),p10_ns=a[2],p90_ns=a[22],max_ns=max(a),stdev_ns=statistics.stdev(a)))
(O/'summary.json').write_text(json.dumps(summary,indent=2))
provenance=dict(commands=commands,inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},qemu=run(['qemu-aarch64-static','--version']).splitlines()[0],compiler=run(['aarch64-linux-gnu-gcc','--version']).splitlines()[0],uname=platform.uname()._asdict(),cpu=Path('/proc/cpuinfo').read_text().split('model name')[1].split('\n')[0],counts=dict(objects=len(binding),hooks=sum(x['hooks'] for x in binding),local_rows=208110,native_rows=5213,tail_rows=24863),sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [V/'bounded_dispatch.c',V/'bounded_dispatch_guest.S',V/'lift_safe_dispatch.c',V/'partial-mode.c']})
(O/'provenance.json').write_text(json.dumps(provenance,indent=2))
for p in T.iterdir():shutil.copy2(p,O/p.name)
print(json.dumps(summary,indent=2))
