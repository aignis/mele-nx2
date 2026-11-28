"""Exact accredited B1 context getter only; permanent inputs are read-only."""
from pathlib import Path
import hashlib,json,re,sys
OLD='ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832'
NEW=OLD.replace('ME1CPU2:', 'ME1CPU3:X18_TLS_CACHE:')
PATTERN='    stp x16, x30, [sp, #-16]!\n    bl _recomp_guest_context_v2\n    mov x6, x16\n    ldp x16, x30, [sp], #16\n'
def rewrite(text):
 if re.search(r'\b[wx]18\b',text):raise ValueError('input already uses x18')
 counts={}
 for reg in ('x6','x7'):
  pattern=PATTERN.replace('mov x6','mov '+reg)
  counts[reg]=text.count(pattern)
  text=text.replace(pattern,'    mov '+reg+', x18\n')
 return text.replace(OLD,NEW),counts
