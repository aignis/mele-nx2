from pathlib import Path
import sys,re,hashlib,json,subprocess
W=Path('/home/icasula/e1-t1490-jumptable');O=Path('/mnt/v/masseffect/me1-sw2/out/126-cpu-jumptable');B=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus')
sys.path.insert(0,str(W/'tools'));from macho_asm_to_elf import convert_line
sys.path.insert(0,'/home/icasula/e2-t1214-profiler/tests/t1205');from transform import transform
raw=(B/'code_111.s').read_text();i=raw.index('.globl _fn_0x57f210\n');e=raw.index('.globl ',i+20);old=raw[i:e];suffix=''
# Preserve the following alignment as part of the unmodified suffix.
last=old.rfind('.p2align');
if last>=0:e=i+last;old=raw[i:e]
new=(O/'generated/code_000.s').read_text();new=new[new.index('.globl _fn_0x57f210\n'):].rstrip()+'\n\n';assert 'UNSUPPORTED' not in new
new='\n'.join(convert_line(l) for l in new.splitlines())+'\n';new=re.sub(r'\bL_(?!fn_)([A-Za-z0-9_]+)',r'L_t1490_\1',new) # function-unique emitter scratch labels
from rewrite_flagm2 import rewrite
from collections import Counter
problems=[];stats=Counter();new=rewrite(new,'_fn_0x57f210',stats,problems);assert not problems,problems
inst,counts=transform(new)
(O/'function.elf.s').write_text(new);(O/'function.profiled.s').write_text(inst)
combined=raw[:i]+inst+raw[e:];(O/'code_111.s').write_text(combined)
assert combined[:i]==raw[:i] and combined[i+len(inst):]==raw[e:]
assert hashlib.sha256((B/'code_111.o').read_bytes()).hexdigest()==json.loads((O.parent/'125-indirect-savedata-prepared/identity-effective.json').read_text())['corpus'][str(B/'code_111.o')]
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
cmd=[cc,'-c','-mcpu=cortex-a78c+crypto',str(O/'code_111.s'),'-o',str(O/'code_111.o')]
r=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(r.stdout+r.stderr);assert not r.returncode,r.stderr
(O/'replacement-proof.json').write_text(json.dumps(dict(reference_object=str(B/'code_111.o'),reference_sha256=hashlib.sha256((B/'code_111.o').read_bytes()).hexdigest(),outside_function_source_equal=True,profiler=counts,command=cmd,object_sha256=hashlib.sha256((O/'code_111.o').read_bytes()).hexdigest()),indent=2))
print('replacement compiled',counts)
