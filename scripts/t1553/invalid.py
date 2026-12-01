from pathlib import Path
import sys,subprocess,json
R=Path(__file__).resolve().parents[2];T=R/'scripts/t1553';E=Path('/home/icasula/e2-t1545-partial');S=R/'runtime/switch/source';B=R/'out/t1553-tests';O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');sys.path.insert(0,str(R/'tools'));from bounded_dispatch_corpus import transform
text,m=transform((T/'overlay_fixture.s').read_text());variants={
 'valid':text,
 'v1-abi':text.replace('.word 2, 0x32500002','.word 2, 2'),
 'bad-local-offset':text.replace('.quad L_fn_0x1000_loc_0x1010 - .','.quad 0x7fffffffffffffff'),
 'bad-tail-tag':text.replace('.quad 0x32544c494154','.quad 0'),
 'bad-native-tag':text+'\n.section lift_bounded_v2_native.invalid,"a",%progbits\n.balign 8\n.quad 0\n.quad _fn_0x1000 - .\n',
 'bad-native-offset':text+'\n.section lift_bounded_v2_native.invalid,"a",%progbits\n.balign 8\n.quad 0x32564954414e\n.quad 0x7fffffffffffffff\n',
 'truncated-native':text+'\n.section lift_bounded_v2_native.invalid,"a",%progbits\n.balign 8\n.byte 1\n'};results={}
for name,source in variants.items():
 p=B/(name+'.S');p.write_text(source);exe=B/('invalid-'+name)
 cmd=['aarch64-linux-gnu-gcc','-fPIE','-pie','-O2','-pthread','-Wl,-z,text,-z,relro,-z,now','-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1',*(['-DEXPECT_INVALID'] if name!='valid' else []),'-I'+str(S),'-I'+str(E/'runtime/bare'),str(p),str(T/'overlay_main.c'),str(T/'overlay_run.S'),str(S/'lift_safe_dispatch.c'),str(S/'partial-mode.c'),str(S/'bounded_dispatch.c'),str(S/'bounded_dispatch_guest.S'),str(E/'runtime/bare/guest_context.c'),str(E/'runtime/bare/guest_context.S'),'-Wl,-T,'+str(S/'safe_dispatch_metadata.ld'),'-Wl,-T,'+str(S/'bounded_dispatch_metadata.ld'),'-o',str(exe)]
 r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,(name,r.stderr)
 r=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(exe)],capture_output=True,text=True,timeout=30);assert r.returncode==0,(name,r.stderr);results[name]=r.stdout.strip()
(O/'invalid-results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results))
