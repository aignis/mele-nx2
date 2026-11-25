#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,sys
root=Path(__file__).resolve().parents[2];d=root/'tests/t98_asc_aarch64';ref=Path('/home/icasula/e2-09-qemu-gate-20261124');b=ref/'mock-build';out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rows=[]
def sha(f):
 h=hashlib.sha256()
 with Path(f).open('rb') as stream:
  for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
 return h.hexdigest()
def run(cmd,name):
 cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,text=True);(out/(name+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=name,command=cmd,rc=q.returncode));(out/'commands.json').write_text(json.dumps(rows,indent=2));print(name,q.returncode,flush=True);assert not q.returncode,(q.stdout+q.stderr)[-6000:]
objs=sorted(b.glob('*.o'));corpus=sorted((ref/'corpus').glob('*.o'));assert len(corpus)==466
common=['aarch64-linux-gnu-gcc','-static','-no-pie','-Wl,--no-gc-sections'];libs=['-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-Wl,--end-group']
plain=out/'reference-relinked';run([*common,'-o',plain,*objs,*libs,*corpus],'plain');assert sha(plain)==sha(b/'lift-host')=='e06d844d2a2e4e307fe7263889fc1f5176f19431b85140f2f98aaa6e95ed6800'
flags=['-O2','-g','-pthread','-fno-omit-frame-pointer','-fshort-wchar','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DLIFT_VC_ASC_IMPORTS','-I'+str(root/'runtime/bare'),'-I'+str(root/'runtime/switch/source'),'-I'+str(root/'runtime/host/include'),'-I'+str(ref/'artifacts/out/codex-imports/final')]
dispatch=(root/'runtime/switch/source/lift_dispatch.c').read_text();old='uint64_t me1_diag_block(uint64_t block) { lift_quota_tick(); return block; }';assert old in dispatch;dispatch=dispatch.replace(old,'volatile uint64_t e2_guest_blocks; uint64_t me1_diag_block(uint64_t block) { __atomic_fetch_add(&e2_guest_blocks,1,__ATOMIC_RELAXED); lift_quota_tick(); return block; }');(out/'dispatch.c').write_text(dispatch)
for name,source in [('probe',d/'probe.c'),('jump_probe',d/'jump_probe.S'),('dispatch',out/'dispatch.c'),('bridge',root/'runtime/switch/source/lift_videocore_bridge.c')]:run(['aarch64-linux-gnu-gcc',*flags,'-c',source,'-o',out/(name+'.o')],name+'-build')
wrap=['-Wl,--wrap=host_shim_hit','-Wl,--wrap=_recomp_call_shim']
binaries={}
for variant in ['baseline','routed']:
 selected=[out/'dispatch.o' if x.name=='lift_dispatch.o' and variant=='routed' else out/'bridge.o' if x.name=='lift_videocore_bridge.o' and variant=='routed' else x for x in objs];exe=out/('lift-host-'+variant);run([*common,*wrap,'-Wl,-Map='+str(out/(variant+'.map')),'-o',exe,*selected,out/'probe.o',out/'jump_probe.o',*libs,*corpus],variant+'-link');binaries[variant]=dict(path=str(exe),sha256=sha(exe))
 for symbol in ['_fn_0x1cf6ec0','_fn_0x1cf6d50','__wrap__recomp_call_shim','_recomp_call_shim','__wrap_host_shim_hit']:
  text=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble='+symbol,exe],text=True);(out/(variant+'-'+symbol+'.asm')).write_text(text)
 assert '__wrap' in (out/(variant+'-_fn_0x1cf6ec0.asm')).read_text(),'GAME_IMPORT_DID_NOT_REACH_WRAPPER'
 image=ref/'guest_image.bin'
result=dict(scope='AArch64 sealed 09 real 466-object game corpus; original VC mock graphics; routed ASC diagnostic transport endpoint only, no Vulkan or CP packet execution',reference_sha256=sha(b/'lift-host'),relink_identical=True,binaries=binaries,image=str(image),image_sha256=sha(image),synthetic_submits=0,objects=[dict(path=str(x),sha256=sha(x)) for x in [*objs,*corpus,*out.glob('*.o')]],sources=[dict(path=str(x),sha256=sha(x)) for x in [d/'probe.c',d/'jump_probe.S',root/'runtime/switch/source/lift_dispatch.c',root/'runtime/switch/source/lift_videocore_bridge.c']]);(out/'build.json').write_text(json.dumps(result,indent=2)+'\n');print('BUILD_COMPLETE',flush=True)
