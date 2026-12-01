from pathlib import Path
import sys,subprocess,json
R=Path(__file__).resolve().parents[2];T=R/'scripts/t1550';E=Path('/home/icasula/e2-t1545-partial');S=E/'runtime/switch/source';B=R/'out/t1550-tests';O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu');sys.path.insert(0,str(R/'tools'));from bounded_dispatch_corpus import transform
text,m=transform((T/'overlay_fixture.s').read_text());assert len(m['rows'])==1 and m['rows'][0]['rip']==0x1010;(B/'overlay.S').write_text(text)
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1','-I'+str(S),'-I'+str(E/'runtime/bare'),str(B/'overlay.S'),str(T/'overlay_main.c'),str(T/'overlay_run.S'),str(S/'lift_safe_dispatch.c'),str(S/'partial-mode.c'),str(R/'runtime/switch/source/bounded_dispatch.c'),str(R/'runtime/switch/source/bounded_dispatch_guest.S'),str(E/'runtime/bare/guest_context.c'),str(E/'runtime/bare/guest_context.S'),'-Wl,-T,'+str(S/'safe_dispatch_metadata.ld'),'-Wl,-T,'+str(R/'runtime/switch/source/bounded_dispatch_metadata.ld'),'-o',str(B/'overlay-qemu')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'overlay-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static',str(B/'overlay-qemu')],capture_output=True,text=True,timeout=30);(O/'overlay-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'overlay-results.json').write_text(json.dumps(dict(command=cmd,report=p.stdout,certificate=m),indent=2));print(p.stdout)
