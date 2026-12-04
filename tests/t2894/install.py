"""Install the corrected C++ helpers without changing canonical T2873 artifacts.
Call patch_context for each generated context; include flags.h alongside it.
patch_shifts accepts legacy single-instruction SHL/SHR/SAR transitions and
fails on unexpected structure, rather than silently retaining old semantics.
"""
from pathlib import Path
import re

def patch_context(text):
 start=text.index('// 64-bit flag setters');end=text.index('// Function pointer type',start)
 return text[:start]+'#include "flags.h"\n\n'+text[end:]

def patch_shifts(text):
 # The old emitter always uses count mask 0x3f and a direct result expression.
 pattern=re.compile(r'(?P<decl>\{ uint(?P<bits>8|16|32|64)_t a = [^\n]*?uint8_t count = [^\n]*? & )0x3f; uint(?:8|16|32|64)_t res;\s*(?P<calc>res = [^;]+;)\s*set_flags_logic_u(?:8|16|32|64)\(ctx, res\);',re.S)
 def replace(m):
  calc=m['calc'];op=0 if calc=='res = a << count;' else 1 if calc=='res = a >> count;' else 2 if re.fullmatch(r'res = \(uint(8|16|32|64)_t\)\(\(\(int(8|16|32|64)_t\)a\) >> count\);',calc) else None
  if op is None:raise ValueError('Unrecognized shift lowering: '+calc)
  bits=m['bits']
  return m['decl']+('0x3f' if bits=='64' else '0x1f')+f'; uint{bits}_t res = flags_shift_u{bits}(ctx,a,count,{op});'
 return pattern.sub(replace,text)
