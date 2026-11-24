#!/usr/bin/env python3
"""Compile/run numeric branches crossing the actual base-RBP store lowering."""
from pathlib import Path
import subprocess,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.rewrite_rbp_tso import rewrite
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
# Exact four-line lowering from code_194.s, _fn_0xa39720, guest 0xa3973e.
root=Path('/home/icasula/e1-b1-real-corpus-20261124/sources/code_194.s')
assert '    mov x16, x25\n    sub x16, x16, #48\n    str x19, [x28, x16]' in root.read_text()
base=""".section .text
.global _fn_0x10
_fn_0x10:
 stp x19, x25, [sp, #-16]!
 str x28, [sp, #-16]!
 mov x28, x0
 mov x25, #48
 mov x19, x1
 // 0x10: MOV [RBP-0x30], RAX
 mov x16, x25
 sub x16, x16, #48
 cbz x2, .+8
 str x19, [x28, x16]
 ldr x0, [x28, x16]
 ldr x28, [sp], #16
 ldp x19, x25, [sp], #16
 ret
"""
c='extern unsigned long _fn_0x10(unsigned long*,unsigned long,unsigned long); int main(void){unsigned long x=7;if(_fn_0x10(&x,42,0)!=7||x!=7)return 1;if(_fn_0x10(&x,42,1)!=42||x!=42)return 2;return 0;}\n'
(out/'main.c').write_text(c)
rows=[]
for name,branch in [('dot','cbz x2, .+8'),('bare','cbz x2, 8'),('tbz','tbz x2, #0, .+8')]:
 src=base.replace('cbz x2, .+8',branch)
 dst,sites=rewrite(src)
 (out/(name+'.s')).write_text(dst)
 exe=out/name
 cmd=['aarch64-linux-gnu-gcc','-static','-O2',out/'main.c',out/(name+'.s'),'-o',exe]
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);assert p.returncode==0,p.stderr
 p=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True);assert p.returncode==0,(name,p.returncode,p.stderr)
 rows.append(dict(case=name,barriers=len(sites),qemu_rc=p.returncode))
# Negative control: b6a66407 inserts a fence but leaves the fixed target stale.
old_source=subprocess.check_output(['git','show','b6a66407:tools/rewrite_rbp_tso.py'],cwd=Path(__file__).resolve().parents[1],text=True)
namespace={'__name__':'old_b1'};exec(compile(old_source,'b6a66407','exec'),namespace)
stale,_=namespace['rewrite'](base)
(out/'stale.s').write_text(stale)
subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(out/'main.c'),str(out/'stale.s'),'-o',str(out/'stale')],check=True,capture_output=True)
negative=subprocess.run(['qemu-aarch64-static',str(out/'stale')]);assert negative.returncode==1,negative.returncode
rows.append(dict(case='old_rewriter_negative',qemu_rc=negative.returncode,expected=1))
pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
for name in ['dot','bare','tbz']:
 subprocess.run([pre+'gcc','-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-c',str(out/(name+'.s')),'-o',str(out/(name+'.o'))],check=True,capture_output=True)
subprocess.run([pre+'ar','rcs',str(out/'numeric.a'),*[str(out/(n+'.o')) for n in ['dot','bare','tbz']]],check=True)
subprocess.run(['python3',str(Path(__file__).resolve().parents[1]/'scripts/t8b_audit_switch_tls.py'),str(out/'numeric.a'),str(out/'isa.json'),'--require-clean'],check=True,capture_output=True)
(out/'results.json').write_text(json.dumps(rows,indent=2));print(rows)
