from pathlib import Path
import subprocess,tarfile,io,json,hashlib,time,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3441';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3441');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];pin='52d4af7ee13b4f708d76349bf00d3b5202aeb599'
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',pin,'scripts/t3359/headers/threads'])))as t:t.extractall(B,filter='data')
for src,name in [(W/('scripts/t3441/thor_lift_threads.c' if '--thor' in sys.argv else 'runtime/switch/source/lift_threads.c'),'lift_threads.c'),(W/'scripts/t3441/bank.c','bank.c')]: (B/name).write_bytes(src.read_bytes())
h=B/'scripts/t3359/headers/threads';incs=['-I'+str(B),'-I'+str(W/'runtime/switch/source'),'-I'+str(W/'runtime/bare'),'-I'+str(W/'runtime/switch/profiler')]+['-I'+str(h/x)for x in ['scripts/t2039','runtime/switch/source','runtime/switch/savedata','runtime/bare']]+['-I'+str(R/'out/codex-imports/final')]
subprocess.run(['aarch64-linux-gnu-objcopy','--redefine-sym','call_guest_thread=unused_guest_thread',str(R/'out/t1931-thor133/objects/sw_threads_asm.o'),str(B/'ctx.o')],check=True)
objects=[B/'ctx.o',R/'out/t1931-thor133/objects/guest_context.o',R/'out/t1931-thor133/objects/guest_context_asm.o',R/'out/t2030-fast-path/linux-objects/lift_sync.o']
cmd=['aarch64-linux-gnu-gcc','-static','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-ffunction-sections','-fdata-sections',*incs,B/'bank.c',*objects,'-Wl,--gc-sections','-o',B/'bank']
p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
results=[]
for mode in ['off','on']:
 p=subprocess.run(['qemu-aarch64-static',str(B/'bank'),mode],capture_output=True,text=True,timeout=60);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;print("\n".join(p.stdout.splitlines()[-2:]),flush=True);results.append(dict(mode=mode,output=p.stdout))
(O/('bank-thor.json' if '--thor' in sys.argv else 'bank.json')).write_text(json.dumps(dict(status='PASS_NATIVE_BANK',headers_commit=pin,sources={n:hashlib.sha256((B/n).read_bytes()).hexdigest()for n in ['bank.c','lift_threads.c']},results=results,scope='T3359 native bank reused with actual runtime source; pthread conditions in ARM64 QEMU. Thor/physical timing unobserved.'),indent=2))
