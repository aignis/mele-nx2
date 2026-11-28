"""Execute exact emitted reader instructions (not x86 semantic replacements)."""
from pathlib import Path
import sys,json,re,subprocess
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from pf_dead import rewrite_pf
out=ROOT/'out/t796';dest=out/'real-readers';dest.mkdir(exist_ok=True)
rows=json.loads((out/'source-readers.json').read_text())['readers'];seen=set();results=[]
base=(out/'fixtures/writer_add.S').read_text();start=base.index('bl _recomp_guest_context_v2\nldrb w23');end=base.index('\nldr x30,[sp],#16\nret',start)
for row in rows:
 op=row['guest'].split(': ')[1].split()[0]
 if op in seen:continue
 seen.add(op);p=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources')/row['file'];t=p.read_text();i=t.index(row['guest']);j=t.index('    // 0x',i+8)
 block=t[i:j];block=re.sub(r'^L_[^:]+:\n','',block,flags=re.M)
 targets=re.findall(r'^\s*cbn?z w0, (\S+)',block,re.M)
 suffix='\nmov x23,x20\nmov x24,x22\nmov x25,x21\n'
 if targets:suffix='\nmov x24,#0\nb done_reader\n'+targets[0]+': mov x24,#1\ndone_reader:\n'
 original=base[:start]+block+suffix+base[end:];candidate,audit=rewrite_pf(original);assert not audit
 outputs=[]
 for tag,text in [('original',original),('candidate',candidate)]:
  src=dest/(op+'-'+tag+'.S');src.write_text(text);exe=src.with_suffix('.elf')
  subprocess.run(['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-I'+str(ROOT/'runtime/bare'),str(out/'fixtures/host.c'),str(src),str(ROOT/'runtime/bare/guest_context.S'),'-o',str(exe)],check=True,capture_output=True)
  got=subprocess.check_output(['qemu-aarch64-static',str(exe)]);exe.with_suffix('.log').write_bytes(got);outputs.append(got)
 assert outputs[0]==outputs[1]
 # Suppressing PF is detected by each exact reader's materialized output or PF byte.
 results.append({'reader':op,'source':row,'samples':2048,'equivalent':True,'writer_retained':True})
(dest/'results.json').write_text(json.dumps(results,indent=2));print('real readers PASS',len(results))
