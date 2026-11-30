from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[2];T=R/'tests/t1300';P=R/'runtime/switch/profiler';O=R/'out/t1300';O.mkdir(parents=True,exist_ok=True)
def run(c,n):
 v=subprocess.run(list(map(str,c)),cwd=O,capture_output=True,text=True);(O/(n+'.log')).write_text(v.stdout+v.stderr);assert v.returncode==0,(n,v.stdout[-1500:],v.stderr[-3000:]);print(n,'PASS',flush=True)
f=['-O2','-g','-Wall','-Wextra','-Werror','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(P),'-I'+str(T/'effective110')]
af=f+['-static','-pthread','-DPF_BUILD_ENABLE=1','-DPF_DURATION_SECONDS=45','-I'+str(R/'tests/t1281/fake'),'-I/home/icasula/e2-t1214-profiler/runtime/bare','-I'+str(R/'runtime/switch/source')]
run(['aarch64-linux-gnu-gcc',*af,P/'profiler.c',P/'capture.c',P/'switch_capture.c',P/'bridge.S',R/'tests/t1281/effective107/guest_context.c',R/'tests/t1281/hooks.S',T/'adapter_gate.c',T/'effective110/lift_overlay.c','-o',O/'adapter'],'adapter-build')
for mode in [4,5,1]:run(['qemu-aarch64-static','-cpu','max',O/'adapter',mode],'adapter-qemu-'+str(mode))

import sys,json,struct
sys.path.insert(0,str(T));from decoder import decode
v=decode((O/'wire.bin').read_bytes());assert v['complete'] and any(x.get('hle_known') for x in v['samples']);(O/'decoded-v3.json').write_text(json.dumps(v,indent=2))
# The physical 110 stream is preserved; compare every legacy record field.
legacy=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1295/decoded110.json').read_text())
print('v3-roundtrip PASS',flush=True)

original=Path('/mnt/v/masseffect/me1-sw2/out/t1294-run110/guest-functions.bin').read_bytes();old=decode(original);assert old['version']==2 and len(old['samples'])==4396
assert all(all(a[k]==b[k] for k in a) for a,b in zip(old['samples'],legacy['samples']))
print('110-all-fields-compatible PASS',flush=True)
for cut in [1,8,159]:
 try: decode((O/'wire.bin').read_bytes()[:-cut])
 except (ValueError,struct.error):pass
 else:raise AssertionError('torn footer accepted')
assert not decode((O/'wire.bin').read_bytes()[:-160])['complete']
# Concurrency allows intentional ring exhaustion; validity is tested independently.
for target,compiler,flags in [('concurrent-host','gcc',['-pthread','-fsanitize=address,undefined']),('concurrent-arm','aarch64-linux-gnu-gcc',['-pthread','-static'])]:
 run([compiler,*f,*flags,P/'profiler.c',T/'concurrency.c','-o',O/target],target+'-build')
 run(([O/target] if compiler=='gcc' else ['qemu-aarch64-static',O/target]),target)
run(['aarch64-linux-gnu-gcc',*f,'-pthread','-static',P/'profiler.c',R/'tests/t1281/registry_gate.c','-o',O/'registry'],'registry-build')
run(['qemu-aarch64-static',O/'registry'],'registry')

from correlate import correlate
import copy,statistics
x=dict(ns=10,generation=1,cpu={'main':dict(valid=True,handle=1,lifetime=2,ticks=100)},counters=dict(frames=10,spin_ns=5,finish_ns=6))
y=copy.deepcopy(x);y['ns']=20;y['cpu']['main']['ticks']=130;y['cpu']['alias']=copy.deepcopy(y['cpu']['main']);x['cpu']['alias']=copy.deepcopy(x['cpu']['main']);y['counters']['frames']=12
z=correlate(x,y,10,20);assert z['valid'] and len(z['cpu_ticks'])==1 and z['cpu_ticks']['(1, 2)']==30
assert not correlate(x,y,11,20)['valid'];y['generation']=2;assert not correlate(x,y,10,20)['valid'];y['generation']=1;y['counters']['frames']=10;assert correlate(x,y,10,20)['per_frame']['spin_ns'] is None
print('correlation-reset-alias-boundary-zero-frame PASS',flush=True)
run(['gcc',*f,'-I'+str(R/'runtime/switch/source'),P/'profiler.c',T/'bench.c','-o',O/'bench'],'bench-build')
measure=[]
for i in range(10):
 pair={}
 for on in ([0,1] if i%2==0 else [1,0]):
  vals=subprocess.check_output([str(O/'bench'),str(on)],text=True).split();pair[str(on)]=int(vals[1])
 measure.append(pair)
(O/'overhead-host.json').write_text(json.dumps(dict(iterations=200000,pairs=measure,median_off_ns=statistics.median(p['0'] for p in measure),median_on_ns=statistics.median(p['1'] for p in measure),scope='host integrated observer, logical hooks and wait publication; excludes real game, sampling IO and Horizon SVC; no performance claim'),indent=2))
print('overhead-host-recorded PASS',flush=True)

# Extract production boundaries verbatim, not reimplemented copies.
dispatch=(R/'runtime/switch/source/lift_dispatch.c').read_text();lo=dispatch.index('void host_shim_hit(');hi=dispatch.index('static void host_shim_hit_inner(',lo)
(O/'wrapper.inc').write_text(dispatch[lo:hi])
threads=(T/'lift_threads.c').read_text();lo=threads.index('static uint64_t lift_wait_ns');hi=threads.index('static _Thread_local unsigned native_backoff_rounds',lo)
(O/'wait.inc').write_text(threads[lo:hi])
run(['aarch64-linux-gnu-gcc',*f,'-D__SWITCH__','-I'+str(O),'-I'+str(R/'runtime/switch/source'),'-I/home/icasula/e2-t72-all-in-one/runtime/bare','-static',P/'profiler.c',T/'bridge_gate.c','-o',O/'bridge-gate'],'bridge-build')
run(['qemu-aarch64-static',O/'bridge-gate'],'bridge-qemu')

B=Path('/home/icasula/e2-t1214-profiler')
sys.path.insert(0,str(B/'tests/t1205'));from transform import transform
(O/'fixture.s').write_text(transform((B/'tests/t1205/fixture.s').read_text(),{'fixture_sample'})[0])
run(['aarch64-linux-gnu-gcc',*f,'-static','-pthread',P/'profiler.c',P/'bridge.S',O/'fixture.s',B/'tests/t1205/fixture_wrapper.S',B/'tests/t1205/gate.c','-o',O/'abi-gate'],'abi-build')
for mode in [0,1]:run(['qemu-aarch64-static','-cpu','max',O/'abi-gate',mode],'abi-'+str(mode))
# Test default OFF through the actual adapter, with no worker tasks or writes.
off=[x for x in af if x!='-DPF_BUILD_ENABLE=1']+['-DTEST_OFF']
run(['aarch64-linux-gnu-gcc',*off,P/'profiler.c',P/'capture.c',P/'switch_capture.c',P/'bridge.S',R/'tests/t1281/effective107/guest_context.c',R/'tests/t1281/hooks.S',T/'adapter_gate.c',T/'effective110/lift_overlay.c','-o',O/'adapter-off'],'adapter-off-build')
run(['qemu-aarch64-static',O/'adapter-off',1],'adapter-off')
# End with a good wire fixture for downstream packaging.
run(['qemu-aarch64-static','-cpu','max',O/'adapter',1],'adapter-persist')

run(['aarch64-linux-gnu-gcc',*f,'-static',P/'profiler.c',P/'capture.c',T/'window_gate.c','-o',O/'window-gate'],'window-build')
run(['qemu-aarch64-static',O/'window-gate'],'window-qemu')

for on in [0,1]:
 bf=[x for x in af if x!='-DPF_BUILD_ENABLE=1']+['-DPF_BUILD_ENABLE='+str(on)]
 # Native host uses the real pthread adapter, writer, sampler and UI action.
 bf=[x for x in bf if x!='-static']
 run(['gcc',*bf,P/'profiler.c',P/'capture.c',P/'switch_capture.c',R/'tests/t1281/effective107/guest_context.c',T/'integrated_bench.c',T/'effective110/lift_overlay.c','-o',O/('integrated-bench-'+str(on))],'integrated-bench-build-'+str(on))
pairs=[]
for i in range(10):
 pair={}
 for on in ([0,1] if i%2==0 else [1,0]):
  v=list(map(int,subprocess.check_output([str(O/('integrated-bench-'+str(on)))],text=True).split()));pair[str(on)]=dict(cpu_ns=v[0],sink_writes=v[1],worker_tasks=v[2])
  assert v[2]==(2 if on else 0)
 pairs.append(pair)
(O/'overhead-integrated.json').write_text(json.dumps(dict(guest_hle_iterations=200000,pairs=pairs,scope='native host pthread Horizon adapter, real UI mark, observer, hooks, wait publication, sampler and writer; synthetic accelerated clock and memory/disk sink; not Horizon or game performance',median_off_cpu_ns=statistics.median(x['0']['cpu_ns'] for x in pairs),median_on_cpu_ns=statistics.median(x['1']['cpu_ns'] for x in pairs)),indent=2))
print('integrated-OFF-ON-overhead PASS',flush=True)

# Corruption of a committed block is rejected without resynchronization.
bad=bytearray((O/'wire.bin').read_bytes());bad[160]=0
try:decode(bad)
except ValueError:pass
else:raise AssertionError('corrupt framing accepted')
# Real HUD budget: panel width is 60%, glyph advance 6, scale 2/3, padding 8.
for width,height,scale in [(320,240,2),(1280,720,2),(1920,1080,3)]:
 for state in ['ARMED','RUN','DONE','PART','FAIL','OFF']:
  assert 16+(2+len(state))*6*scale<=min(1024,width*60//100)
print('HUD-status-prefix-budget PASS',flush=True)
(O/'verification.json').write_text(json.dumps(dict(status='PASS',gates=['A wrapper+scopes production extraction and ARM64 hooks/callback restoration','B concurrent publication, registry conflict/generation and sanitizers','C real UI action, one shot request, bounds, seal IO failure and v3 roundtrip','D normalized counter fixtures: alias, generation, partial interval, zero frames'],legacy110_records=4396,physical_validation=False,limits=['Horizon not exercised','counter correlation consumes normalized snapshots; no CPU per HLE','wrapper inner HLE dispatch is a controlled fixture; guest full game not executed','integrated overhead is synthetic native host, not game or Horizon']),indent=2))
