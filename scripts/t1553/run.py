from pathlib import Path
import subprocess,json,hashlib,sys
R=Path(__file__).resolve().parents[2];T=R/'scripts/t1553';S=Path('/home/icasula/e2-t1545-partial/runtime/switch/source');E=S.parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');B=R/'out/t1553-tests';B.mkdir(exist_ok=True,parents=True)
text=(E/'runtime/bare/libc_shims.c').read_text();a=text.index('extern uint64_t call_guest_cb');b=text.index('#else',a);(B/'actual-callback.h').write_text(text[a:b])
V=R/'runtime/switch/source'
pie='--pie' in sys.argv
tag='qemu-pie' if pie else 'qemu'
flags=['-I'+str(V),'-O2',*(['-fPIE','-pie','-Wl,-z,text,-z,relro,-z,now'] if pie else ['-static']),'-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1','-DLIFT_SAFE_TEST_ONLY=1','-DLIFT_TERMINAL_TEST','-DLIFT_WAIT_GRAPH','-I'+str(S),'-I'+str(B),'-I'+str(E/'runtime/bare')]
sources=[V/'lift_safe_dispatch.c',V/'partial-mode.c',S/'lift_terminal_record.c',S/'lift_terminal_exit.c',S/'lift_sync.c',T/'test.c',T/'baseline.c',T/'failure.S',R/'runtime/switch/source/bounded_dispatch.c',R/'runtime/switch/source/bounded_dispatch_guest.S',E/'runtime/bare/guest_context.c',E/'runtime/bare/guest_context.S']
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.returncode,p.stderr[-2000:]);return p.stdout
run(['aarch64-linux-gnu-gcc',*flags,*sources,'-Wl,-T,'+str(V/'safe_dispatch_metadata.ld'),'-Wl,-T,'+str(V/'bounded_dispatch_metadata.ld'),'-o',B/tag],tag+'-build');results={}
for mode in ['normal','io-fail','short-write','watchdog','entry-reject','wrong-owner','ambiguous','internal-call']:
 log=B/(mode+'.journal');log.unlink(missing_ok=True);results[mode]=run(['qemu-aarch64-static',*(['-L','/usr/aarch64-linux-gnu'] if pie else []),B/tag,mode,log],tag+'-'+mode).strip()
results['state_cases_per_mode']=640;results['actual_callback_sha256']=hashlib.sha256(text[a:b].encode()).hexdigest()
(O/(tag+'-results.json')).write_text(json.dumps(results,indent=2));print(json.dumps(results))
