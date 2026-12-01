from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';T=R/'scripts/t1545';O=Path('/mnt/v/masseffect/me1-sw2/out/130-partial-stop');B=Path('/home/icasula/e2-t1545-tests');B.mkdir(exist_ok=True)
text=(R/'runtime/bare/libc_shims.c').read_text();a=text.index('extern uint64_t call_guest_cb');b=text.index('#else',a);callback=text[a:b];(B/'actual-callback.h').write_text(callback);(O/'callback-source-sha256.txt').write_text(hashlib.sha256(callback.encode()).hexdigest()+'\n')
def run(cmd,name):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=30);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.returncode,p.stderr[-2500:]);return p.stdout
flags=['-O2','-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1','-DLIFT_SAFE_TEST_ONLY=1','-DLIFT_TERMINAL_TEST','-DLIFT_WAIT_GRAPH','-I'+str(S),'-I'+str(B),'-I'+str(R/'runtime/bare')]
sources=[S/'lift_safe_dispatch.c',S/'partial-mode.c',S/'lift_terminal_record.c',S/'lift_terminal_exit.c',S/'lift_sync.c',T/'test_partial.c'];results={}
for cc,tag,extra,prefix in [('gcc','host',[],[]),('gcc','asan',['-fsanitize=address,undefined'],[]),('aarch64-linux-gnu-gcc','qemu',['-static'],['qemu-aarch64-static'])]:
 assembly=[T/'failure.S',S/'safe_dispatch_guest.S',R/'runtime/bare/guest_context.c',R/'runtime/bare/guest_context.S'] if tag=='qemu' else []
 binary=B/tag;run([cc,*flags,*extra,*sources,*assembly,'-o',binary],tag+'-build')
 for mode in ['normal','io-fail','short-write','watchdog','entry-reject']:
  log=B/(tag+'-'+mode+'.journal');log.unlink(missing_ok=True);results[tag+'-'+mode]=run([*prefix,binary,mode,log],tag+'-'+mode).strip()
  if mode not in ['io-fail','short-write']:
   text=log.read_text();assert 'guest_sp_numeric=0xffffffffffffffff' in text and 'vec31=' in text and 'quiescence=unknown teardown=forbidden' in text
(O/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results))
