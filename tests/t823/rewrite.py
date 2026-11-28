"""Exact accredited B1 context getter only; permanent inputs are read-only."""
from pathlib import Path
import hashlib,json,re,sys
OLD='ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832'
NEW=OLD.replace('ME1CPU2:', 'ME1CPU3:X18_TLS_CACHE:')
PATTERN='    stp x16, x30, [sp, #-16]!\n    bl _recomp_guest_context_v2\n    mov x6, x16\n    ldp x16, x30, [sp], #16\n'
def rewrite(text):
 if re.search(r'\b[wx]18\b',text):raise ValueError('input already uses x18')
 n=text.count(PATTERN)
 return text.replace(PATTERN,'    mov x6, x18\n').replace(OLD,NEW),n
if __name__=='__main__':
 src,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=False);rows=[]
 for p in sorted(src.glob('*.s')):
  original=p.read_text();candidate,n=rewrite(original);q=out/p.name;q.write_text(candidate)
  assert candidate.count('    mov x6, x18\n')==n
  assert candidate.replace('    mov x6, x18\n',PATTERN).replace(NEW,OLD)==original
  rows.append(dict(input=str(p),output=str(q),input_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(q.read_bytes()).hexdigest(),templates=n))
 (out.parent/'corpus.json').write_text(json.dumps(rows,indent=2))
 assert len(rows)==460 and sum(x['templates'] for x in rows)==885405
 print('EXACT_REWRITE_PASS',len(rows),sum(x['templates'] for x in rows))
