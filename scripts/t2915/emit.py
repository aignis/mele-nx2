"""Terminal-inclusive straight-line lowering of the preserved instruction C++ emitter.
Input must have explicit case-PC bodies; unknown structures fail instead of guessing.
Semantic helpers/context are those patched by T2894. No reference body is changed.
"""
import re,json,hashlib
from pathlib import Path

def emit(source):
 matches=list(re.finditer(r"^case (0x[0-9a-f]+)ULL:\{",source,re.M))
 assert matches and source.rstrip().endswith('default:fail(ctx->rip);}}')
 bodies={}
 for i,m in enumerate(matches):
  end=matches[i+1].start() if i+1<len(matches) else source.index('default:fail(ctx->rip);}}',m.end())
  s=source[m.end():end].rstrip();assert s.endswith('}')
  pc=int(m[1],16);assert pc not in bodies;bodies[pc]=s[:-1]
 normal={}
 for pc,b in bodies.items():
  m=re.search(r'ctx->rip=(0x[0-9a-f]+)ULL;return;\s*$',b)
  if not m:continue
  prefix=b[:m.start()]
  # CMOV conditions are allowed; control transfer, callback, and opaque exits are not.
  if re.search(r'\b(return|goto|fail)\b|ctx->rip',prefix):continue
  target=int(m[1],16)
  if target>pc and target in bodies:normal[pc]=(target,prefix)
 lengths={}
 def length(pc,seen):
  if pc not in normal:return 1
  assert pc not in seen,'cycle in linear run'
  if pc not in lengths:lengths[pc]=1+length(normal[pc][0],seen|{pc})
  return lengths[pc]
 for pc in normal:length(pc,set())
 out=['#include "contract.h"',
 'extern "C" uint64_t candidate_budget(GuestContext*ctx,uint64_t quota){',
 'if(!quota||ctx->rip==0x300000||ctx->rip==0x1234cafe)return 0;',
 't2893_dispatch();uint64_t consumed=0;switch(ctx->rip){']
 for pc in bodies:
  n=lengths.get(pc,0)
  out.append(f'case 0x{pc:x}ULL:')
  if n>=2:out.append(f'if(quota>={n})goto run_{pc:x};')
  out.append('{'+bodies[pc].replace('return;', 'return 1;')+'}')
 out.append('default:fail(ctx->rip);}')
 for pc,(target,prefix) in normal.items():
  out.append(f'run_{pc:x}:{{{prefix}\nctx->rip=0x{target:x}ULL;++consumed;}}')
  out.append(f'goto run_{target:x};' if target in normal else f'goto terminal_{target:x};')
 for pc,b in bodies.items():
  if pc not in normal:out.append(f'terminal_{pc:x}:{{'+b.replace('return;', 'return consumed+1;')+'}')
 out.append('}')
 return '\n'.join(out)+'\n',dict(instructions=len(bodies),linear_instructions=len(normal),grouped_entries=sum(n>=2 for n in lengths.values()),max_run=max(lengths.values()))
if __name__=='__main__':
 import sys
 src=Path(sys.argv[1]).read_text();candidate,stats=emit(src)
 Path(sys.argv[2]).write_text(candidate)
 print(json.dumps(stats))
