"""Compose existing PC cases only; no decoding, new semantics, or native fallback."""
from pathlib import Path
import subprocess,re,hashlib,shutil

def compose(pc,generated,arm,tree):
 marker=f'case 0x{pc:x}ULL:'
 if marker in tree:return None # an explicit semantic failure, not a missing composition
 command=['rg','-l','-F',marker,str(generated),'-g','chunk_*.cpp'] if shutil.which('rg') else ['grep','-r','-l','-F','--include=chunk_*.cpp',marker,str(generated)]
 r=subprocess.run(command,capture_output=True,text=True)
 if r.returncode==1:return None
 assert r.returncode==0,r.stderr
 paths=r.stdout.splitlines();assert len(paths)==1,paths
 path=Path(paths[0]);source=path.read_text();asm=(arm/('code_'+path.stem.split('_')[1]+'.s')).read_text()
 roots=[int(m,16) for m in re.findall(r'^\.globl _fn_0x([0-9a-f]+)',asm,re.M)]
 root=max(n for n in roots if n<=pc);end=min((n for n in roots if n>root),default=1<<64)
 cases=list(re.finditer(r'^case (0x[0-9a-f]+)ULL:',source,re.M));parts=[]
 for i,m in enumerate(cases):
  n=int(m[1],16)
  if root<=n<end and m[0] not in tree:
   finish=cases[i+1].start() if i+1<len(cases) else source.index('default:',m.end())
   parts.append(source[m.start():finish])
 assert parts and any(marker in part for part in parts)
 body=''.join(parts);result=tree.replace('default:fail(ctx->rip);',body+'default:fail(ctx->rip);')
 return result,dict(pc=hex(pc),root=hex(root),end=hex(end),chunk=path.name,chunk_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),added_cases=len(parts),slice_sha256=hashlib.sha256(body.encode()).hexdigest())
