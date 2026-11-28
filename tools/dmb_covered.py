"""T836: remove ISHLD only across explicitly validated pure integer operations.

In normal memory within a common ISH domain, every load ordered by the first
barrier is also before the intact full ISH; no intervening memory event exists.
The full ISH orders all those loads against all subsequent memory events.
Labels, control flow, system effects, directives and unknowns invalidate this
local argument. No runtime/TSO setting changes and no instruction motion.
"""
import re
REG=r'(?:[xw](?:[0-9]|[12][0-9]|30)|[xw]zr)'
IMM=r'#[+-]?(?:0x[0-9a-f]+|[0-9]+)'
ARG=rf'(?:{REG}|{IMM})'
# Counts are exact; assembler enforces encoding/width constraints subsequently.
OPS={'mov':2,'movz':2,'movn':2,'movk':2,'add':3,'adds':3,'sub':3,'subs':3,
 'and':3,'ands':3,'orr':3,'eor':3,'bic':3,'bics':3,'orn':3,'eon':3,
 'lsl':3,'lsr':3,'asr':3,'ror':3,'ubfx':4,'sbfx':4,'bfi':4,'bfxil':4,
 'ubfiz':4,'sbfiz':4,'extr':4,'cmp':2,'cmn':2,'tst':2,'neg':2,'negs':2,
 'mvn':2,'mul':3,'madd':4,'msub':4,'sxtb':2,'sxth':2,'sxtw':2,'uxtb':2,'uxth':2}
def code(line):return line.partition('//')[0].strip().lower()
def excluded(text):
 return bool(re.search(r'^\s*(?:\.(?:macro|endm|rept|endr|irp|irpc|include|incbin|if\w*|else|endif|exitm|purgem)\b|#|/\*)',text,re.M|re.I) or '/*' in text or '*/' in text)
def pure(s):
 parts=s.split(None,1)
 if len(parts)!=2 or parts[0] not in OPS:return False
 args=[a.strip() for a in parts[1].split(',')];n=OPS[parts[0]]
 if len(args)==n+1 and parts[0] in {'movz','movn','movk','add','adds','sub','subs','and','ands','orr','eor','bic','bics','orn','eon','cmp','cmn','tst','neg','negs','mvn'}:
  if not re.fullmatch(r'(?:lsl|lsr|asr|ror) '+IMM,args.pop()):return False
 return len(args)==n and bool(re.fullmatch(REG,args[0])) and all(re.fullmatch(ARG,a) for a in args[1:])
def rewrite(text):
 if excluded(text):return text,[]
 lines=text.splitlines(keepends=True);pending=None;deletions=[]
 for i,line in enumerate(lines):
  s=code(line)
  if not s:continue
  if s=='dmb ishld':pending=i
  elif s=='dmb ish':
   if pending is not None:deletions.append({'line':pending+1,'cover_line':i+1})
   pending=None
  elif not pure(s):pending=None
 removed={x['line']-1 for x in deletions}
 return ''.join(s for i,s in enumerate(lines) if i not in removed),deletions
