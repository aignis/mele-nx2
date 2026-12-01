"""T1554: retain exact effective 127 HLE while adding the accepted PARTIAL scopes."""
from pathlib import Path
import hashlib,json,subprocess,struct
R=Path('/home/icasula/e2-t1554-compose130');O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-dispatch-prepared');D=O/'repaired-runtime';D.mkdir(exist_ok=True)
B=O.parent/'125-indirect-savedata-prepared';P=O.parent/'130-partial-stop';C=O.parent/'130-bounded-cpu-pie'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
original=Path('/home/icasula/e2-t1516-compose127/runtime/switch/build-127-jumptable-corpus-ME1/sw_libc_shims.o')
reference=json.loads((O.parent/'127-jumptable-corpus-prepared/identity-effective.json').read_text())['runtime']['sw_libc_shims.o'];assert sha(original)==reference
cmd=json.loads((B/'shim-compile-commands.json').read_text())[1];src=Path(cmd[cmd.index('-c')+1]);assert sha(B/'sw_libc_shims.o')==reference
baseline=cmd.copy();baseline[baseline.index('-o')+1]=str(D/'baseline-sw_libc_shims.o')
with (D/'baseline-build.log').open('w') as f:subprocess.run(baseline,stdout=f,stderr=subprocess.STDOUT,check=True)
def executable(path):
 b=Path(path).read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n,idx=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];t=ss[idx];st=b[t[4]:t[4]+t[5]]
 return {st[s[0]:st.index(0,s[0])].decode():b[s[4]:s[4]+s[5]] for s in ss if s[2]&4}
assert executable(original)==executable(D/'baseline-sw_libc_shims.o'),'effective baseline code differs'
text=src.read_text();helper=(P/'source/runtime/bare/libc_shims.c').read_text().split('/* Provisional HLE')[0];assert 'lsp_call_guest_cb' in helper
assert text.count('call_guest_cb(fn,')==2
patched=helper+text.replace('call_guest_cb(fn,','lsp_call_guest_cb(fn,')
needle='uint64_t hle_dispatch_frame(const char *name,const uint64_t *args,LiftHleResult *result) {\n';assert patched.count(needle)==1
patched=patched.replace(needle,needle+' if(!lift_partial_enter())lift_partial_park();\n')
needle='#endif\n return value;\n}\nstatic uint64_t hle_dispatch_same';assert patched.count(needle)==1
patched=patched.replace(needle,'#endif\n lift_partial_leave();\n return value;\n}\nstatic uint64_t hle_dispatch_same')
restored=patched.removeprefix(helper).replace('lsp_call_guest_cb(fn,','call_guest_cb(fn,').replace(' if(!lift_partial_enter())lift_partial_park();\n','').replace(' lift_partial_leave();\n','');assert restored==text
source=D/'sw_libc_shims.c';source.write_text(patched)
prod=cmd.copy();prod[prod.index('-c')+1]=str(source);prod[prod.index('-o')+1]=str(D/'sw_libc_shims.o');prod[1:1]=['-I'+str(C/'source/runtime/switch/source'),'-DLIFT_SAFE_DISPATCH=1','-DLIFT_SAFE_PARTIAL_MODE=1']
with (D/'production-build.log').open('w') as f:subprocess.run(prod,stdout=f,stderr=subprocess.STDOUT,check=True)
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(D/'sw_libc_shims.o')],text=True)
for name in ['lift_savedata_hle','lift_partial_enter','lift_partial_leave','lift_partial_park']:assert ' U '+name in nm,name
receipt=dict(source_reference=str(src),source_reference_sha256=sha(src),reference_object_sha256=reference,baseline_executable_sections_exact=True,baseline_executable_sections=len(executable(original)),only_partial_scope_insertions=True,callback_helper_identical_to_T1545=True,savedata_hook_preserved=True,object_sha256=sha(D/'sw_libc_shims.o'),commands=[baseline,prod],new_compilation_before_composition=1)
(D/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('REPAIRED HLE PASS',receipt['object_sha256'])
