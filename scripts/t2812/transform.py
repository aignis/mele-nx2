from pathlib import Path
import sys
kind,src,dst=sys.argv[1:];s=Path(src).read_text()
if kind=='libc':
 old='        extern int me1_math_dispatch_frame(const char *, const uint64_t *, uint64_t *, uint64_t, LiftHleResult *);\n';assert s.count(old)==1;s=s.replace(old,'')
 old='if (me1_math_dispatch_frame(name, a, &mret, GUEST_SIZE, result))';assert s.count(old)==1;s=s.replace(old,'if (me1_math_dispatch_op(operation, a, &mret, GUEST_SIZE, result))')
 old='uint64_t hle_dispatch_frame(const char *name,const uint64_t *args,LiftHleResult *result) {';i=s.index(old);before=s[:i];assert before.endswith('}\n');before=before[:-2]+' if(route->operation==LIFT_OP_UNKNOWN) route->operation=me1_math_resolve(name);\n}\n';s=before+s[i:]
else:
 assert s.count('extern uint8_t guest[];')==1;s=s.replace('extern uint8_t guest[];','extern uint8_t *guest;').replace('#include "../switch/source/lift_hle_route.h"','#include "lift_hle_route.h"')
Path(dst).write_text(s)
