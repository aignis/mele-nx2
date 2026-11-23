"""Independent conversion worker; use existing site liveness, without unused entry stats."""
import argparse,collections,json,re,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('elf',type=Path);p.add_argument('target',type=Path);p.add_argument('compiler');a=p.parse_args()
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import macho_asm_to_elf as convert
from rewrite_flagm2 import rewrite
convert.convert(a.source,a.elf);text=a.elf.read_text();stats=collections.Counter();problems=[]
if re.search(r'^\s*(?:axflag|xaflag)\b',text,re.M):text=rewrite(text,a.elf.name,stats,problems)
if problems:raise RuntimeError(problems[:3])
a.target.write_bytes(text.replace('cntpct_el0','cntvct_el0').encode());obj=a.target.with_suffix('.o')
cmd=[a.compiler,'--target=aarch64-none-elf','-mcpu=cortex-a78c+crypto','-c',str(a.target),'-o',str(obj)]
r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);a.target.with_suffix('.log').write_bytes(r.stdout)
if r.returncode:raise RuntimeError(r.stdout.decode(errors='replace'))
print(json.dumps(dict(stats)))
