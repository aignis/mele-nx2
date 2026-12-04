"""Certify selected wrapper/TLS objects and retain atomic/read-TP archive members."""
from pathlib import Path
import subprocess,json,hashlib,sys
from audit_chain import parse,closure
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2825';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dis(p,n):return parse(subprocess.check_output(['aarch64-linux-gnu-objdump','-dr','--disassemble='+n,str(p)],text=True))[n]
def member(archive,symbol,output):
 rows=subprocess.check_output(['aarch64-linux-gnu-nm','-A','--defined-only',archive],text=True,stderr=subprocess.DEVNULL).splitlines()
 names={x.split(':')[1] for x in rows if x.split()[-1]==symbol};assert len(names)==1,names
 name=names.pop();output.write_bytes(subprocess.check_output(['aarch64-linux-gnu-ar','p',archive,name]));return dict(archive=archive,archive_sha256=sha(archive),member=name,path=str(output),sha256=sha(output))
atomic=member('/usr/lib/gcc-cross/aarch64-linux-gnu/13/libgcc.a','__aarch64_ldadd8_relax',O/'atomic.o')
tls=member('/opt/devkitpro/libounce/lib/libounce.a','__aarch64_read_tp',O/'readtp.o')
native=json.loads((R/'out/t2814/control/receipt.json').read_text())['selected']
reports={}
for mode,inputs in [('thor',[(next(p for p in native if p.endswith('/lift_fast_libc.o')),'lift_fast_threadid'),(next(p for p in native if p.endswith('/lift_threads.o')),'me1_current_slot'),(str(O/'atomic.o'),'__aarch64_ldadd8_relax')]),('switch',[(str(R/'out/t2309-f3/lift_fast_libc.o'),'lift_fast_threadid'),(str(R/'out/t2309-f3/lift_threads.o'),'me1_current_slot'),(str(O/'readtp.o'),'__aarch64_read_tp')])]:
 functions={n:dis(p,n) for p,n in inputs};report=closure(functions,'lift_fast_threadid');report['inputs']=[dict(path=p,symbol=n,sha256=sha(p)) for p,n in inputs];reports[mode]=report
 assert report['status']=='PASS_SCALAR_CLOSED_CHAIN',report
 for p,n in inputs:
  if p in native:assert sha(p)==native[p]
 print(mode,report['status'],report['reachable'],flush=True)
reports.update(atomic=atomic,tls=tls)
(O/'objects.json').write_text(json.dumps(reports,indent=2)+'\n')
# Independently check the re-linked Thor ELF and the exact selected bridge.
from certify import certify
candidate,_=certify(O/'on/thor.elf');assert candidate['status']=='PASS_SCALAR_CLOSED_CHAIN'
(O/'candidate-closure.json').write_text(json.dumps(candidate,indent=2)+'\n')
text=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble=_recomp_call_shim',str(O/'on/thor.elf')],text=True)
(O/'candidate-bridge.asm').write_text(text)
assert 'lift_fast_threadid>' in text
