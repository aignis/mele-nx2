"""Resolve measurement symbols from the exact selected ELF; never reuse another link's addresses."""
from pathlib import Path
import subprocess,json,hashlib

def resolve(elf,out):
 p=subprocess.run(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',str(elf).replace('V:/','/mnt/v/')],capture_output=True,text=True,check=True)
 names=['g_threads','vo_flips','calls','enabled','owner'];syms={l.split()[-1]:int(l.split()[0],16) for l in p.stdout.splitlines() if len(l.split())==3 and l.split()[-1] in names}
 assert set(syms)==set(names)
 evidence=dict(elf=str(elf),sha256=hashlib.sha256(Path(elf).read_bytes()).hexdigest(),selected_nm=syms)
 (out/'nm-selected.json').write_text(json.dumps(evidence,indent=2))
 (out/'symbols.json').write_text(json.dumps({'g_threads':syms['g_threads'],'vo_flips':syms['vo_flips'],**{'ring_'+n:syms[n] for n in ['calls','enabled','owner']}},indent=2))
