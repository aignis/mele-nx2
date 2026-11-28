from pathlib import Path
import sys,json
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from dmb_covered import rewrite,pure
from verify import verify
out=r/'out/t837';out.mkdir(parents=True,exist_ok=True)
limits=['L_label:','1:','L_label: add x1,x2,x3','b L_label','b.eq L_label','cbz x1,L_label','tbz x1,#1,L_label','br x1','ret','bl call','blr x1','ldr x1,[x2]','str x1,[x2]','ldp x1,x2,[x3]','stp x1,x2,[x3]','ldapr x1,[x2]','ldar x1,[x2]','stlr x1,[x2]','ldxr x1,[x2]','stxr w1,x2,[x3]','ldadd x1,x2,[x3]','prfm pldl1keep,[x1]','dc cvau,x1','ic ivau,x1','tlbi vmalle1','mrs x1,nzcv','msr nzcv,x1','svc #0','hvc #0','brk #0','dmb ishld','dmb ishst','dmb sy','dsb ish','isb','ssbb','sb','wfe','unknown x1,x2','cfinv','.inst 0xd503201f','.word 0xd503201f','.byte 0','.p2align 4','.balign 8','.space 4','.fill 1,4,0','.org 128','.ascii "xx"','.text','.section .text','add x1,x2,symbol','add x1,x2,[x3]','mov x1,sp','mov sp,x1','add x1,x2,#1; ldr x3,[x4]','mov x1,x2 ! opaque']
excluded=['.macro M\n.endm','.rept 1\n.endr','.irp p,1\n.endr','.irpc p,a\n.endr','.include "x"','.incbin "x"','.if 0\n.endif','#include "x"','/* opaque */']
results=[]
for s in limits:
 before='dmb ishld\n'+s+'\ndmb ish\n';after,w=rewrite(before)
 # Another ISHLD may itself be removed, never the first across a barrier.
 assert not any(x['line']==1 for x in w),s
 verify(before,after,w)
 try:verify(before,before.replace('dmb ishld\n','',1),[{'line':1,'cover_line':len(before.splitlines())}])
 except AssertionError:pass
 else:raise AssertionError(('verifier false acceptance',s))
 results.append(s)
for s in excluded:
 before='dmb ishld\nadd x1,x2,x3\ndmb ish\n'+s+'\n'
 assert rewrite(before)==(before,[]),s
 try:verify(before,before.replace('dmb ishld\n',''),[{'line':1,'cover_line':3}])
 except AssertionError:pass
 else:raise AssertionError(s)
 results.append(s)
for s in ['', 'add x1,x2,x3','movz x16,#0xffff,lsl #16','eor w4,w15,w15,lsr #4','ubfx w5,w5,#4,#1','cmp x1,#0','madd x1,x2,x3,x4','// comment\nadds x1,x2,#1']:
 before='dmb ishld\n'+s+'\ndmb ish\n';after,w=rewrite(before);assert len(w)==1,s
 verify(before,after,w);assert rewrite(after)==(after,[])
# Final stronger barrier and every other byte must survive.
for change in ['dmb ishst','', 'dmb sy']:
 try:verify('dmb ishld\ndmb ish\n',change+'\n',[{'line':1,'cover_line':2}])
 except AssertionError:pass
 else:raise AssertionError('changed covering barrier accepted')
(out/'tests.json').write_text(json.dumps({'pass':True,'negative_boundaries':results,'positive_cases':8,'idempotence':True,'cover_intact':True},indent=2))
print('TEST PASS',len(results),'negative boundaries')
