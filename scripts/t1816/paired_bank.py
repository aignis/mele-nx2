from pathlib import Path
import subprocess,json,time,hashlib
H=Path(__file__).resolve().parent;O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp');B=Path('/tmp/me1-build/t1816');T=Path('/home/icasula/e1-t1446-terminal-runtime');E=Path('/home/icasula/e2-t1173-hle-indexed')
# Compile the unchanged positive bridge fixture with the newly bound decline provider.
cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-fshort-wchar','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-DLIFT_NOLOG','-I'+str(H/'include'),'-I'+str(T/'runtime/bare'),'-I/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source','-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final',*[str(p) for p in [H/'paired-fixture.c',H/'probe.S',H/'callback.S',T/'runtime/bare/guest_call.S',H/'candidate-lift_dispatch.c',H/'paired-dependencies.S',H/'savedata-decline.c',T/'runtime/switch/source/sw_trampoline.S',Path('/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source/lift_terminal_record.c'),E/'runtime/switch/source/lift_fast_libc.c',T/'runtime/bare/guest_context.c',T/'runtime/bare/guest_context.S',B/'shim-linux.o']],'-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_mutex_unlock','-pthread','-lm','-o',str(B/'paired')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'paired-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
terminal=B/('terminal-'+str(time.time_ns())+'.log')
p=subprocess.run(['qemu-aarch64-static',str(B/'paired'),str(terminal)],capture_output=True,text=True,timeout=60);(O/'paired.log').write_text(p.stdout+p.stderr);print('PAIRED',p.returncode,p.stdout,p.stderr);assert p.returncode==0
(O/'paired-command.json').write_text(json.dumps(cmd,indent=2)+'\n')

t=terminal.read_text();assert 'event=paired_complete' in t and 'hle=memcmp' in t and 'result=0xffffffffffffffff' in t and 'returned=1' in t
(O/'paired-terminal.log').write_text(t)
(O/'paired-results.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,command=cmd,terminal_sha256=hashlib.sha256(t.encode()).hexdigest(),terminal_path=str(terminal),scope='Real terminal dispatcher trampoline; fixture depth/slot and unrelated video/equeue/math/GNM adapters; no scheduler/physical claim'),indent=2)+'\n')
