import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from rewrite_spin_yield import rewrite

def check(body, count):
 out, sites=rewrite(body)
 assert len(sites)==count,(body,sites)
 assert rewrite(body)==(out,sites)
 if count:
  try: rewrite(out)
  except ValueError: pass
  else: raise AssertionError('double instrumentation')
check('loop:\n ldr x0, [x28]\n cbz x0, loop\n ret\n',1)
check('loop:\n add x0,x0,#1\n cbz x0,loop\n ret\n',0)
check('loop:\n ldr x0,[x28]\n bl guest\n b loop\n',0)
check('loop:\n ldr x0,[x28]\n str x0,[x28]\n b loop\n',0)
# A call on an alternative exit path must not hide the closed read cycle.
check('loop:\n ldr x0,[x28]\n cbz x0,again\n bl guest\n ret\nagain:\n b loop\n',1)
print('detection controls PASS')

check('loop:\n ldaxr x0,[x28]\n stlxr w1,x0,[x28]\n cbnz w1,loop\n ret\n',0)
