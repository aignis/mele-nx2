"""Contiguous actual deletion sites followed by sandboxed exact writer blocks."""
from pathlib import Path
import re,sys,json,hashlib
from selector import accept
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from cfinv_dead import rewrite
from verify import verify
p=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_000.s');text=p.read_text();lines=text.splitlines(keepends=True);_,audit=rewrite(text);found=[]
for deletion in audit:
 start=deletion['line']-1;comment=None
 for i in range(start+1,min(start+12,len(lines))):
  if re.match(r'\s*// 0x[0-9a-f]+:',lines[i]):comment=i;break
  s=lines[i].strip()
  if s and not re.fullmatch(r'L_[\w.$]+:',s):break
 if comment is None:continue
 end=comment+1
 while end<len(lines) and not re.match(r'\s*(?:// 0x[0-9a-f]+:|L_|\.)',lines[end]):end+=1
 body=''.join(lines[comment:end])
 if not accept(body):continue
 if 'strb w4, [x6, #0x9c]' not in body:continue
 snippet=''.join(lines[start:end]);src='_fn_0x1:\n'+snippet+'\nret\n';new,removed=rewrite(src)
 if len(removed)!=1:continue
 verify(src,new,removed)
 found.append({'body':snippet,'game_block':True,'source':str(p),'source_sha256':hashlib.sha256(text.encode()).hexdigest(),'first_line':start+1,'last_line':end,'description':lines[comment].strip(),'removed':1})
 if len(found)==4:break
assert len(found)>=2
(r/'out/t832/positive-fixtures.json').write_text(json.dumps(found,indent=2));print('REAL POSITIVE SITES',len(found))
