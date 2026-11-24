#!/usr/bin/env python3
"""Reassemble only into a fresh ext4 output dir and compare source provenance.
No input modification. Explicit local compiler flag matches recorded lower recipe.
"""
from pathlib import Path
import concurrent.futures,json,sys,time,subprocess,hashlib,struct

def sections(p):
 b=p.read_bytes();assert b[:6]==b'\x7fELF\x02\x01'
 off=struct.unpack_from('<Q',b,40)[0];ents,n,st=struct.unpack_from('<HHH',b,58)
 hs=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*ents) for i in range(n)]
 strings=b[hs[st][4]:hs[st][4]+hs[st][5]]
 def name(st,off):return st[off:st.index(0,off)].decode()
 data={name(strings,h[0]):(h,b[h[4]:h[4]+h[5]]) for h in hs}
 rels=[]
 for sn,(h,blob) in data.items():
  if h[1]!=4:continue
  sym=hs[h[6]];syms=b[sym[4]:sym[4]+sym[5]];strh=hs[sym[6]];strs=b[strh[4]:strh[4]+strh[5]]
  for i in range(0,len(blob),24):
   ro,ri,ra=struct.unpack_from('<QQq',blob,i);no=struct.unpack_from('<I',syms,(ri>>32)*24)[0]
   rels.append((sn,ro,ri&0xffffffff,name(strs,no),ra))
 return {s:hashlib.sha256(v[1]).hexdigest() for s,v in data.items() if v[0][1]==1},rels

def main():
 root=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(exist_ok=False);start=time.monotonic()
 def one(src):
  obj=dest/(src.stem+'.o');cmd=['clang-19','--target=aarch64-none-elf','-mcpu=cortex-a78c+crypto','-c',str(src),'-o',str(obj)];t=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True)
  if r.returncode:return dict(file=src.name,rc=r.returncode,error=r.stderr)
  a,ar=sections(root/'objects'/obj.name);b,br=sections(obj)
  return dict(file=src.name,rc=0,seconds=time.monotonic()-t,sections_match=a==b,relocations_match=ar==br,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),original_sections=a,rebuilt_sections=b)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:rows=list(ex.map(one,sorted((root/'sources').glob('*.s'))))
 result=dict(seconds=time.monotonic()-start,files=len(rows),passes=sum(x.get('sections_match',False) and x.get('relocations_match',False) for x in rows),rows=rows)
 (dest/'results.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='rows'},flush=True)
 for r in rows:
  if not r.get('sections_match') or not r.get('relocations_match'):print(r,flush=True)
if __name__=='__main__':main()
