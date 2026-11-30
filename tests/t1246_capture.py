#!/usr/bin/env python3
"""Exercise existing capture harness at ordinal 8000; no NRO or console changes."""
from pathlib import Path
import sys,subprocess,json,hashlib
root=Path('/home/icasula/e3-t1172-capture')
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
source=(root/'tests/t1172_capture/integrated.cpp').read_text().replace('9472','8000').replace('51791','47677')
needle='auto c=T1172::Parse("d0b46c74 8000");'
checks='// Same predicate and counter as vk_rasterizer.cpp:383-387, HLE before Next.\n auto selected=T1172::Parse("d0b46c74 8000\\n");\n assert(selected.program==0xd0b46c74 && selected.ordinal==8000);\n unsigned captures=0;\n T1141::ordinal=0;\n for(unsigned i=1;i<=8001;++i){\n   unsigned before=T1141::ordinal;\n   for(auto other:{uint64_t(0),uint64_t(0x1234)}){\n     bool isolate=other==selected.program;auto id=isolate?T1141::Next():0;assert(!id);\n   }\n   assert(T1141::ordinal==before);\n   bool isolate=uint64_t(0xd0b46c74)==selected.program;\n   auto id=isolate?T1141::Next():0;\n   captures+=selected.program && isolate && id==selected.ordinal;\n }\n assert(captures==1 && T1141::ordinal==8001);\n T1141::ordinal=0;\n '
assert needle in source
source=source.replace(needle,checks+needle)
(out/'integrated.cpp').write_text(source)
driver=(root/'tests/t1172_capture/test.py').read_text().replace('R=Path(__file__).resolve().parents[2]', 'R=Path('+repr(str(root))+')').replace("R/'tests/t1172_capture/integrated.cpp'",repr(str(out/'integrated.cpp'))).replace('9472','8000').replace('51791','47677').replace('51790','47676')
(out/'driver.py').write_text(driver)
command=['python3',str(out/'driver.py'),str(out/'qemu'),str(root/'out/final/tree')]
with (out/'test.log').open('w') as f:p=subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
assert p.returncode==0,(out/'test.log').read_text()[-4000:]
(out/'me1-dispatch-capture.cfg').write_bytes(b'd0b46c74 8000\n')
receipt=dict(command=command,status='PASS',selector='hex program, decimal per-program post-HLE direct-dispatch ordinal; one match at 8000; other programs do not advance counter',scope='Existing QEMU persistence harness at new ordinal; submit/timeline/resources are fixtures; generated production source order checked. Not a GPU, Horizon or guest run.',config_sha256=hashlib.sha256((out/'me1-dispatch-capture.cfg').read_bytes()).hexdigest())
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS selector and 20 persistence cases',out)
