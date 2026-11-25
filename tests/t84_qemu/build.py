#!/usr/bin/env python3
"""Reuse a sealed 09 CPU bench, prove the original relink, then add wrappers only."""
import argparse,subprocess,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);root=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
b=a.reference/'mock-build';ref=b/'lift-host';assert sha(ref)=='e06d844d2a2e4e307fe7263889fc1f5176f19431b85140f2f98aaa6e95ed6800';objs=sorted(b.glob('*.o'));corpus=sorted((a.reference/'corpus').glob('*.o'));assert len(corpus)==466
common=['aarch64-linux-gnu-gcc','-static','-no-pie','-Wl,--no-gc-sections'];libs=['-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-Wl,--end-group'];commands=[]
def run(cmd,label):
 commands.append([str(x) for x in cmd]);q=subprocess.run(commands[-1],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(a.out/(label+'.log')).write_text(q.stdout);assert q.returncode==0,q.stdout
plain=a.out/'reference-relinked';run([*common,'-o',plain,*objs,*libs,*corpus],'plain');assert sha(plain)==sha(ref),'BASELINE_RELINK_IDENTITY_CHANGED'
obj=a.out/'perturb.o';run(['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread','-c',root/'tests/t84_qemu/perturb.c','-o',obj],'wrapper-build');binary=a.out/'lift-host-t84';wrap=['-Wl,--wrap='+n for n in ['hle_dispatch_frame','pthread_mutex_lock','pthread_mutex_unlock']];run([*common,*wrap,'-Wl,-Map='+str(a.out/'link.map'),'-o',binary,*objs,obj,*libs,*corpus],'instrumented');asm=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble=host_shim_hit',binary],text=True);(a.out/'host_shim_hit.asm').write_text(asm);assert '__wrap_hle_dispatch_frame' in asm,'WRAPPER_NOT_REACHED_IN_FINAL_ELF'
# Call-site proof can include an optimized .part function; inspect lift_dispatch.o relocations.
rel=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',b/'lift_dispatch.o'],text=True);assert 'hle_dispatch_frame' in rel
result={'status':'BUILT_BENCH_ONLY','reference_binary':str(ref),'reference_sha256':sha(ref),'relink_identical':True,'binary':str(binary),'binary_sha256':sha(binary),'image':str(a.reference/'guest_image.bin'),'image_sha256':sha(a.reference/'guest_image.bin'),'source_reference':'09 accepted formal CPU/runtime bench; corpus 466, VC mock, Oodle; not NRO/renderer/Horizon','objects':[{'path':str(x),'sha256':sha(x)} for x in [*objs,*corpus]],'wrapper_source_sha256':sha(root/'tests/t84_qemu/perturb.c'),'commands':commands};(a.out/'build.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['objects','commands']},indent=2))
