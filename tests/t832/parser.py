"""Opaque source, control flow and independent-verifier rejection regressions."""
from pathlib import Path
import sys,json
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from cfinv_dead import rewrite
from verify import verify
cases={}
for directive in ('.inst 0xd503201f','.byte 0x1f,0x20,0x03,0xd5','.word 0xd503201f','.long 0xd503201f','.quad 0','.ascii "x"','.section .text','.text','.p2align 2','.unknown x','.global x; mrs x0,nzcv','#opaque','add x0,x0,#1; mrs x1,nzcv'):
 cases[directive]=('cfinv\n'+directive+'\nadds x3,x20,x21',0)
for directive in ('.include "x.s"','.rept 2\nnop\n.endr','.if 1\nnop\n.endif','.macro m\nnop\n.endm','.irp n,1,2\nnop\n.endr'):
 cases[directive]=('cfinv\nadds x3,x20,x21\n'+directive+'\ncfinv\nadds x3,x20,x21',0)
cases.update({
 'dotted':('cfinv\nb .L_kill\nmrs x0,nzcv\n.L_kill: adds x3,x20,x21',1),
 'numeric_forward':('cfinv\nb 1f\nmrs x0,nzcv\n1: adds x3,x20,x21',1),
 'numeric_backward':('b 2f\n1: adds x3,x20,x21\nb 3f\n2:\ncfinv\nb 1b\n3:',1),
 'same_line':('cfinv\nb L_kill\nL_kill: adds x3,x20,x21',1),
 'duplicate':('cfinv\nb L_dup\nL_dup: adds x3,x20,x21\nL_dup: mrs x0,nzcv',0),
 'unresolved':('cfinv\nb absent\nadds x3,x20,x21',0),
 'conditional_unresolved':('cfinv\ncbz x0,absent\nadds x3,x20,x21',0),
 'fallthrough_function':('cfinv\n_fn_0x2:\nadds x3,x20,x21',0),
 'tail_function':('cfinv\nb _fn_0x2\n_fn_0x2:\nadds x3,x20,x21',0),
 'never_killed_loop':('cfinv\nL_loop: cbnz x0,L_loop\nadds x3,x20,x21',0),
 'same_line_opaque':('cfinv\nb L_kill\nL_kill: .inst 0xd503201f\nadds x3,x20,x21',0),
 'flag_cond':('cfinv\nccmp x0,x1,#0,eq\nadds x3,x20,x21',0),
 'rmif':('cfinv\nrmif x0,#0,#2\nadds x3,x20,x21',0),
 'setf':('cfinv\nsetf8 w0\nadds x3,x20,x21',0),
 'vector_unknown':('cfinv\nfcsel d0,d1,d2,cs\nadds x3,x20,x21',0),
 'helper_call_barrier':('cfinv\nstp x16, x30, [sp, #-16]!\nbl _recomp_guest_context_v2\nmov x6, x16\nldp x16, x30, [sp], #16\nadds x3,x20,x21',0),
 'second_invert':('cfinv\ncfinv\nadds x3,x20,x21',1),
})
results=[]
for name,(body,count) in cases.items():
 src='_fn_0x1:\n'+body+'\nret\n';new,audit=rewrite(src)
 assert len(audit)==count,(name,audit);verify(src,new,audit)
 if count==0:
  first=next(i for i,l in enumerate(src.splitlines()) if l.strip()=='cfinv' or l.endswith(': cfinv'))
  if src.splitlines()[first].strip()=='cfinv':
   forced=''.join(l for i,l in enumerate(src.splitlines(keepends=True)) if i!=first)
   try:verify(src,forced,[{'line':first+1}])
   except AssertionError:pass
   else:raise AssertionError(('verifier accepted forced deletion',name))
 results.append({'case':name,'removed':count})
o=r/'out/t832';o.mkdir(parents=True,exist_ok=True);(o/'parser.json').write_text(json.dumps(results,indent=2))
print('PARSER PASS',len(results))
