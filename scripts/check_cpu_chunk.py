"""Run an original ME1 function against its actually emitted chunk and runtime bridges.
Native uses original x86 bytes, ARM uses the whole code_012.o, with unused dependencies
terminating explicitly. This does not claim all 46 functions or the entire corpus.
"""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--arm',action='store_true');p.add_argument('--host-context',action='store_true');p.add_argument('--negative-unsupported',type=lambda s:int(s,0));p.add_argument('--chunk',type=Path,required=True);p.add_argument('--trampoline',type=Path,required=True);p.add_argument('--callback',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if a.arm:
 cc='aarch64-linux-gnu-gcc';nm='aarch64-linux-gnu-nm';src=root/'tools/difftest/chunk'
 subprocess.run([cc,'-O2','-c',str(src/'whole_function.c'),'-o',str(out/'harness.o')],check=True)
 subprocess.run([cc,'-c',str(src/'callback_probe.S'),'-o',str(out/'probe.o')],check=True)
 objects=[a.chunk.resolve(),a.trampoline.resolve(),a.callback.resolve(),out/'harness.o',out/'probe.o']
 runtime_objects=objects[:3]
 if a.host_context:
  for source,name in [('guest_context.c','context.o'),('guest_context.S','context_asm.o')]:
   target=out/name;subprocess.run([cc,'-O2','-I'+str(root/'runtime/bare'),'-c',str(root/'runtime/bare'/source),'-o',str(target)],check=True);runtime_objects.append(target)
  objects=runtime_objects+objects[3:]
 defined=set();undefined=set()
 for o in objects:
  for line in subprocess.check_output([nm,str(o)],text=True).splitlines():
   words=line.split()
   if len(words)>=2:
    if words[-2]=='U':
     if o in runtime_objects:undefined.add(words[-1])
    else:defined.add(words[-1])
 # Context reset may lower to the host C library memset. Resolve that symbol
 # from the linked libc; retain traps for every unexecuted guest/runtime helper.
 library={'memset'} if a.host_context else set()
 missing=sorted(undefined-defined-library)
 (out/'unexecuted_dependencies.S').write_text('.text\n'+''.join('.global '+s+'\n'+s+':\n b '+('unexpected_cpu_unsupported' if s=='_recomp_unsupported_instruction' else 'unexpected')+'\n' for s in missing))
 subprocess.run([cc,'-static','-no-pie',*map(str,objects),str(out/'unexecuted_dependencies.S'),'-o',str(out/'arm')],check=True)
 executed=subprocess.run(['qemu-aarch64-static',str(out/'arm'),str(a.image.resolve()),str(out/'arm.bin')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30)
 print(executed.stdout,end='');(out/'arm-run.txt').write_text(executed.stdout)
 if a.negative_unsupported is not None:
  needle=f'CONTROL_UNSUPPORTED site=0x{a.negative_unsupported:x} function=0xb9c30'
  if executed.returncode!=83 or needle not in executed.stdout:raise RuntimeError('wrong old-code negative: '+str(executed.returncode))
  (out/'negative.json').write_text(json.dumps({'control':'old code expected failure, NOT a positive semantics PASS','test_pass':True,'exit':executed.returncode,'site':hex(a.negative_unsupported),'chunk_sha256':h(a.chunk),'output':executed.stdout},indent=2))
  print('WHOLE_FUNCTION_OLD_NEGATIVE_PASS expected_unsupported=1');sys.exit(0)
 if executed.returncode:raise RuntimeError('ARM execution failed '+str(executed.returncode))
 (out/'arm-inputs.json').write_text(json.dumps({'objects':[{'path':str(o),'sha256':h(o)} for o in runtime_objects],'unexecuted_dependencies':missing,'image_sha256':h(a.image)},indent=2))
else:
 clang='C:/Program Files/LLVM/bin/clang.exe'
 subprocess.run([clang,'-O2','-w','-fms-runtime-lib=dll','-D_CRT_SECURE_NO_WARNINGS',str(root/'tools/difftest/chunk/whole_function.c'),'-o',str(out/'native.exe')],check=True)
 subprocess.run([str(out/'native.exe'),str(a.image.resolve()),str(out/'native.bin')],check=True,timeout=30)
 def unix(p):
  s=str(p.resolve()).replace(chr(92),'/');return '/mnt/'+s[0].lower()+s[2:]
 arm_command=['wsl','-e','python3',unix(Path(__file__)),'--arm','--chunk',unix(a.chunk),'--trampoline',unix(a.trampoline),'--callback',unix(a.callback),'--image',unix(a.image),'--out',unix(out)]
 if a.host_context:arm_command+=['--host-context']
 if a.negative_unsupported is not None:arm_command+=['--negative-unsupported',hex(a.negative_unsupported)]
 subprocess.run(arm_command,check=True)
 if a.negative_unsupported is not None:print('WHOLE_FUNCTION_OLD_NEGATIVE_PASS expected_unsupported=1');sys.exit(0)
 native=(out/'native.bin').read_bytes();arm=(out/'arm.bin').read_bytes()
 if len(native)!=32*208 or arm!=native:
  first=next((i for i,(x,y) in enumerate(zip(native,arm)) if x!=y),None)
  raise RuntimeError('whole function mismatch offset='+str(first)+' bytes='+str((len(native),len(arm))))
 result={'status':'PASS','cases':32,'entry':'0xb9c30','x86':'original image bytes, SysV ABI','ARM':'entire emitted code_012.o via actual runtime callback and shim bridge','scope':'one complete function, count0/8/16/24/32, bit offsets0..7, 1024-byte streams; 25 cases execute vector body including two VPMULHUW sites','unexecuted_dependencies':'explicit trap, not claimed covered','not_covered':['other 45 functions','short stream memcpy branch','all memory and register side effects','TLS/join/concurrency','x87/MMX aliasing'],'result_sha256':h(out/'native.bin'),'image_sha256':h(a.image),'arm_inputs':json.loads((out/'arm-inputs.json').read_text())}
 (out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print('WHOLE_FUNCTION_DIFFERENTIAL_PASS cases=32 runtime_callback=1 runtime_shim=1')
