"""Positive deletions and adversarial CFG tests using production PF fixtures in QEMU."""
from pathlib import Path
import sys, subprocess, json
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from pf_dead import rewrite_pf,PARITY,AF,HELPER,STORE,AFSTORE
out=Path(sys.argv[1]);fixtures=out/'fixtures';dest=out/'positive';dest.mkdir(exist_ok=True)
base=(fixtures/'dead_overwrite.S').read_text()
# Make x16 provably dead between two writers; first PF is killed by second writer.
needle='mov x3,x21'
positive=base.replace(needle,'mov x16,#0\n'+needle)
variants={'af':positive,'pf_only':positive.replace('    eor w5, w5, w3\n    ubfx w5, w5, #4, #1\n','').replace('    '+AFSTORE,'')}
results=[]
for name,original in variants.items():
 rewritten,audit=rewrite_pf(original)
 assert len(audit)==1,(name,audit)
 assert rewrite_pf(rewritten)[0]==rewritten
 assert rewritten.count(AFSTORE)==original.count(AFSTORE)
 assert len(original.splitlines())-len(rewritten.splitlines())==(6 if name=='af' else 10)
 outputs=[]
 for tag,text in [('original',original),('candidate',rewritten)]:
  src=dest/(name+'-'+tag+'.S');src.write_text(text);exe=src.with_suffix('.elf')
  subprocess.run(['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-I'+str(ROOT/'runtime/bare'),str(fixtures/'host.c'),str(src),str(ROOT/'runtime/bare/guest_context.S'),'-o',str(exe)],check=True,capture_output=True)
  got=subprocess.check_output(['qemu-aarch64-static',str(exe)]);exe.with_suffix('.log').write_bytes(got);outputs.append(got)
 assert outputs[0]==outputs[1],name
 results.append({'name':name,'samples':2048,'deleted':audit})
 # A PF reader, call, unknown opcode or live temporary on a successor forbids this deletion.
 for barrier in ['bl observe_pf','hint #0','ldrb w23,[x16,#0x9c]','mov x23,x4','mov x23,x6','mov x23,x16','cbz x22,99f\n99: bl observe_pf']:
  modified=original.replace('mov x16,#0',barrier+'\nmov x16,#0')
  assert not rewrite_pf(modified)[1],barrier
 # Branch bypassing the second writer must preserve incoming PF.
 branch=original.replace('mov x16,#0','cbz x22,99f\nmov x16,#0').replace('bl _recomp_guest_context_v2\nldrb','99: bl _recomp_guest_context_v2\nldrb')
 assert not rewrite_pf(branch)[1]
 # Even a known target function is a tail-call boundary, never a local successor.
 tail=original.replace('mov x16,#0','b _fn_0x123\n_fn_0x123: mov x16,#0')
 assert not rewrite_pf(tail)[1]
 # Label entering any instruction of a macro prevents recognition.
 labeled=original.replace('    eor w4, w4, w4, lsr #2','interior: eor w4, w4, w4, lsr #2',1)
 assert not rewrite_pf(labeled)[1]
(dest/'results.json').write_text(json.dumps(results,indent=2));print('positive/adversarial PASS',len(results))
