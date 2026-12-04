"""Prepare paired tree bank; no guest instruction is rewritten."""
from pathlib import Path
import hashlib,json,re,shutil,subprocess
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2887';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest={}
parts=['.arch armv8.4-a\n.text\n']
for file,pc in [('code_245.s','0xe90700'),('code_386.s','0x1753e10')]:
 p=R/'out/t2354-f41/sources'/file;s=p.read_text();start=s.index('_fn_'+pc+':');end=s.index('\n.globl ',start)
 body=s[start:end]
 if pc=='0xe90700':body=body.replace('_fn_'+pc+':','_fn_'+pc+'_body:',1)
 parts.append('.global _fn_'+pc+('_body' if pc=='0xe90700' else '')+'\n'+body+'\n')
 manifest[file]=dict(sha256=sha(p),extracted_sha256=hashlib.sha256(body.encode()).hexdigest(),transform='extract function; child entry label renamed for snapshot wrapper only')
(O/'reference.S').write_text(''.join(parts))
for name in ['tree.cpp','machine.h','recomp_context.h']:shutil.copyfile(R/'out/t2873/generated'/name,O/name)
for name in ['bank.cpp','bridge.S']:shutil.copyfile(W/'tests/t2887'/name,O/name)
bank=(W/'tests/t2873/bank.cpp').read_text();fixture=bank[bank.index('  Arena m(0x2800000);'):bank.index('  // Independent expected list search')]
(O/'fixture.inc').write_text(fixture)
manifest['T2873']={n:sha(O/n) for n in ['tree.cpp','machine.h','recomp_context.h','fixture.inc']}
(O/'inputs.json').write_text(json.dumps(manifest,indent=2))
print('prepared',O)
