#!/usr/bin/env python3
"""Differential checks of real index operands and flags context; assemble both."""
from pathlib import Path
import json, re, subprocess, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.rewrite_rbp_tso import rewrite
repo=Path(__file__).resolve().parents[1];root=Path('/home/icasula/e1-b1-real-corpus-20261124/sources')
out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
old={"__name__":"old_b1"}
exec(compile(subprocess.check_output(['git','show','790422fb:tools/rewrite_rbp_tso.py'],cwd=repo,text=True),'790422fb','exec'),old)
rows=[]
fixed_blocks={}
for name,pc,arm,fence in [('code_018.s','0x110912','str q0, [x28, x16]','dmb ish'),('code_022.s','0x14a041','ldr q2, [x28, x16]','dmb ishld'),('code_012.s','0xb92d5','strb w20, [x28, x16]','dmb ish')]:
 text=(root/name).read_text();start=re.search(r'^\s*// '+pc+r':[^\n]*',text,re.M);next_comment=re.search(r'^\s*// 0x',text[start.end():],re.M)
 block=text[start.start():start.end()+next_comment.start()]
 src='.section .text\n.global _fn_0x10\n_fn_0x10:\n'+block
 unchanged,sites=old['rewrite'](src);assert unchanged==src and not sites
 diag=[];fixed,sites=rewrite(src,diag);assert len(sites)==1 and sites[0]['fence']==fence
 if fence=='dmb ish':assert re.search(r'dmb ish\s*\n\s*'+re.escape(arm),fixed)
 else:assert re.search(re.escape(arm)+r'\s*\n\s*dmb ishld',fixed)
 assert rewrite(fixed)[0]==fixed
 fixed_blocks[pc]=fixed[fixed.index('    //'):]
 for variant,s in [('old',unchanged),('fixed',fixed)]:
  target=out/(pc+'-'+variant+'.s');target.write_text(s)
  subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-c',str(target),'-o',str(target.with_suffix('.o'))],check=True,capture_output=True)
 rows.append(dict(file=name,guest_pc=pc,arm=arm,fence=fence,old_missing=True,fixed_correct=True,diagnostics=diag))
# The source line supplied by the reviewer is from the 790422fb transformed copy.
# Its guest PC anchors the same original INC block without relying on line numbers.
text=(root/'code_013.s').read_text()
for pc in ['0xbfbb8','0xbfbbb']:
 start=re.search(r'^\s*// '+pc+r':[^\n]*',text,re.M);n=re.search(r'^\s*// 0x',text[start.end():],re.M)
 block=text[start.start():start.end()+n.start()];src='_fn_0x10:\n'+block
 diag=[];fixed,sites=rewrite(src,diag);assert fixed==src and not sites
 flags=[d for d in diag if '[x6,' in d['arm']]
 assert len(flags)==2 and all(d['origin']=='internal_flags_context' for d in flags),flags
 rows.append(dict(file='code_013.s',guest_pc=pc,flags_unmodified=True,diagnostics=flags))
unknown='_fn_0x10:\n // 0x10: MOV [RAX+RBP], RDX\n str x22, [x6]\n'
diag=[];fixed,sites=rewrite(unknown,diag);assert fixed==unknown and not sites and diag[0]['origin']=='indeterminate'
# A proven RBP frame does not establish that base+RBP is private.
frame='_fn_0x10:\n // 0x10: MOV RBP, RSP\n mov x25, x26\n // 0x13: MOV [RSP+RBP-0x20], BL\n strb w20, [x28, x16]\n'
assert len(rewrite(frame)[1])==1
# Execute the three corrected, extracted lowerings under ARM64 QEMU.
prologue=' stp x20, x23, [sp, #-16]!\n stp x24, x25, [sp, #-16]!\n stp x26, x28, [sp, #-16]!\n mov x28, x0\n mov x25, #16\n'
epilogue=' ldp x26, x28, [sp], #16\n ldp x24, x25, [sp], #16\n ldp x20, x23, [sp], #16\n ret\n'
assembly='.section .text\n'
for name,pc,setup,finish in [('index_store','0x110912',' mov x24, #0\n',''),('index_load','0x14a041',' mov x23, #0\n',' mov v0.16b, v2.16b\n'),('index_byte','0xb92d5',' mov x26, #64\n mov w20, #90\n','')]:
 assembly+='.global '+name+'\n'+name+':\n'+prologue+setup+fixed_blocks[pc]+finish+epilogue
(out/'execute.s').write_text(assembly)
c="""typedef unsigned char vec __attribute__((vector_size(16)));
extern void index_store(void*,vec); extern vec index_load(void*); extern void index_byte(void*);
int main(void){unsigned char a[128]={0};vec v={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16};index_store(a,v);for(int i=0;i<16;i++)if(a[36+i]!=v[i])return 1;for(int i=0;i<16;i++)a[16+i]=v[i];vec r=index_load(a);for(int i=0;i<16;i++)if(r[i]!=v[i])return 2;index_byte(a);return a[48]!=90;}
"""
(out/'execute.c').write_text(c)
subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2',str(out/'execute.c'),str(out/'execute.s'),'-o',str(out/'execute')],check=True,capture_output=True)
p=subprocess.run(['qemu-aarch64-static',str(out/'execute')],capture_output=True,text=True);assert p.returncode==0,p.stderr
rows.append(dict(case='real_lowerings_qemu',returncode=p.returncode))
(out/'results.json').write_text(json.dumps(rows,indent=2));print('PASS: 3 real missing-barrier regressions, 2 exact flags-context controls, indeterminate and frame-index cases')
