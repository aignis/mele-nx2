"""Run T981 contracts against indexed bodies, preserving per-object wake policy."""
from pathlib import Path
import sys
R=Path(__file__).resolve().parents[2]
source=(R/'runtime/bare/libc_shims.c').read_text()
enum=next(l for l in source.splitlines() if l.startswith('enum { HI_NONE'))
script=(R/'tests/t981/run.py').read_text()
needle="(a.out/'sync_dispatch.inc').write_text(dispatch)"
# Exercise the actual indexed MutexLock/Unlock body in all existing condition tests.
prefix=enum+'\nunsigned index=str_eq(name,"scePthreadMutexLock")?HI_MUTEX:str_eq(name,"scePthreadMutexUnlock")?HI_UNLOCK:0;\n'
script=script.replace(needle,'dispatch='+repr(prefix)+'+dispatch\n'+needle)
exec(compile(script,str(R/'tests/t981/run.py'),'exec'),{'__file__':str(R/'tests/t981/run.py')})
