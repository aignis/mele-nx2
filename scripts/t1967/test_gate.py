"""Exercise linked ELF gate with code and inline data, plus malformed hook rejection."""
from pathlib import Path
import subprocess,json
from verify_elf import check
from build import PAT
p=Path('/tmp/me1-build/t1967/gate-test');p.mkdir(parents=True,exist_ok=True)
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';results=[]
for called in [False,True]:
 src=p/('yes.s' if called else 'no.s');elf=src.with_suffix('.elf')
 src.write_text('.text\n.global _start\n.type _start,%function\n_start:\n'+('bl pf_bridge\n' if called else 'nop\n')+'ret\n.word 0x94000001\n.global pf_bridge\n.type pf_bridge,%function\npf_bridge:\nret\n')
 subprocess.run([cc,'-nostdlib','-Wl,-e,_start',str(src),'-o',str(elf)],check=True)
 r=check(elf);assert r['pf_bridge_calls']==int(called),r;results.append(r)
 bad=b'    // PF BEGIN\n    bl pf_bridge\n    // PF END\n';assert PAT.sub(b'',bad)==bad
 out=Path('/mnt/v/masseffect/me1-sw2/out/t1967/gate-tests.json');out.write_text(json.dumps(dict(status='PASS',cases=results,malformed_hook_not_removed=True),indent=2)+'\n');print('PASS linked clean/calling/data gates and malformed hook')
