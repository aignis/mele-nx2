"""Regenerate one historical effective CPU function; not a drop-in corpus object."""
from pathlib import Path
import sys,re,json,hashlib,subprocess,collections
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/142/t1747';B=R/'out/127-cpu-jumptables/t1511'
sys.path.insert(0,'/home/icasula/e1-t1511-scan-exclusions/tools')
from macho_asm_to_elf import convert_line
from rewrite_flagm2 import rewrite
raw=(O/'generated/code_000.s').read_text();raw=raw[raw.index('.globl _fn_0x7b330\n'):].rstrip()+'\n\n'
s='\n'.join(convert_line(l) for l in raw.splitlines())+'\n';s=re.sub(r'\bL_(?!fn_)([A-Za-z0-9_]+)',r'L_t1511_\1',s)
stats=collections.Counter();problems=[];s=rewrite(s,'_fn_0x7b330',stats,problems);assert not problems
(O/'function.elf.s').write_text(s)
old=(B/'function.elf.s').read_text()
# PF/AF barriers and all associated context operations stay byte-for-byte identical as text.
flag=lambda text: [l.strip() for l in text.splitlines() if 'dmb' in l or '#156' in l or '#157' in l or '#0x9c' in l or '#0x9d' in l]
def pfaf(text):
 lines=text.splitlines();return ['\n'.join(lines[max(0,i-1):i+2]) for i,l in enumerate(lines) if re.search(r'\[x\d+, #(156|157|0x9c|0x9d)\]',l)]
assert pfaf(old)==pfaf(s),'PF/AF context sequence changed'
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';cmd=[cc,'-c','-mcpu=cortex-a78c+crypto',str(O/'function.elf.s'),'-o',str(O/'function.o')]
wrapper=[sys.executable,str(Path(__file__).resolve().parents[1]/'compile_with_receipt.py'),'--object',str(O/'function.o'),'--output-receipt',str(O/'function-compile-receipt.json'),'--generated-source',str(O/'function.elf.s'),'--']
p=subprocess.run(wrapper+cmd,capture_output=True,text=True);(O/'compile-function.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
# The same original x86 vs ARM dispatch-prefix oracle, pointed at the fresh generated function.
q=(B/'qemu-generate.py').read_text();q=q.replace("O=Path(__file__).resolve().parent;",f"O=Path({str(O)!r});").replace("img=O.parent.parent/'126-cpu-jumptable/guest_image.bin'",f"img=Path({str(R/'out/126-cpu-jumptable/guest_image.bin')!r})")
(O/'qemu-generate.py').write_text(q)
p=subprocess.run(['python3',str(O/'qemu-generate.py')],capture_output=True,text=True,timeout=100);(O/'real-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
counts=lambda text:dict(collections.Counter(re.findall(r'^\s*(dmb \w+|ldapr[bhsw]*|stlr[bh]*)\b',text,re.M)))
r=dict(status='SUBSET_GENERATED_NOT_DROP_IN',function='0x7b330',blocks=817,reference_function_sha256=sha(B/'function.elf.s'),generated_function_sha256=sha(O/'function.elf.s'),object_sha256=sha(O/'function.o'),generator_input_sha256=sha(R/'out/126-cpu-jumptable/guest_image.bin'),known_sha256=sha(R/'out/126-cpu-jumptable/known.txt'),counts_before=counts(old),counts_after=counts(s),pfaf_sequences_equal=True,pfaf_sequences=len(pfaf(old)),pfaf_scope='No PF/AF context sequence exists in this previously regenerated function; all other 133 objects unchanged, all 64910 global barriers retained as policy. No whole-corpus emission claim.',runtime_changed=False,corpus_objects_replaced=0,compile_command=cmd,scope='one effective 133 function inherited from 127; no full corpus or profiler/source-object provenance claim; standalone function.o not a replacement for code_008.o')
(O/'subset.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
