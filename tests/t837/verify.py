"""Separate forward witness checker: does not import the optimizer or its lexer."""
import re
# Independently specified grammar; broadening optimizer alone must fail verification.
def allowed(line):
 p=line.strip().lower().split(None,1)
 if len(p)!=2:return False
 arities={2:'mov movz movn movk cmp cmn tst neg negs mvn sxtb sxth sxtw uxtb uxth',3:'add adds sub subs and ands orr eor bic bics orn eon lsl lsr asr ror mul',4:'ubfx sbfx bfi bfxil ubfiz sbfiz extr madd msub'}
 n=next((n for n,ops in arities.items() if p[0] in ops.split()),None)
 if n is None:return False
 a=[x.strip() for x in p[1].split(',')]
 if len(a)==n+1:
  if p[0] not in 'movz movn movk add adds sub subs and ands orr eor bic bics orn eon cmp cmn tst neg negs mvn'.split():return False
  if not re.fullmatch(r'(lsl|lsr|asr|ror) #[+-]?(0x[0-9a-f]+|[0-9]+)',a.pop()):return False
 reg=r'(?:[wx](?:[0-9]|[12][0-9]|30)|[wx]zr)'
 return len(a)==n and re.fullmatch(reg,a[0]) is not None and all(re.fullmatch(reg+r'|#[+-]?(?:0x[0-9a-f]+|[0-9]+)',x) for x in a[1:])
def verify(before,after,witnesses):
 lines=before.splitlines(keepends=True);deleted=set()
 for w in witnesses:
  i=w['line']-1;j=w['cover_line']-1
  assert 0<=i<j<len(lines) and i not in deleted
  assert lines[i].split('//',1)[0].strip().lower()=='dmb ishld'
  assert lines[j].split('//',1)[0].strip().lower()=='dmb ish'
  for middle in lines[i+1:j]:
   s=middle.split('//',1)[0].strip()
   assert not s or allowed(s),('non-pure witness',s)
  deleted.add(i)
 if deleted:
  for line in lines:
   s=line.strip().lower()
   assert not re.match(r'(?:\.(?:macro|endm|rept|endr|irp|irpc|include|incbin|if\w*|else|endif|exitm|purgem)\b|#)',s)
  assert '/*' not in before and '*/' not in before
 assert not any(w['cover_line']-1 in deleted for w in witnesses)
 assert ''.join(s for i,s in enumerate(lines) if i not in deleted)==after
 return True
