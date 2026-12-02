"""Stop the existing T2115 replay at its first SIGSEGV, before its handler."""
import ctypes as C
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

OUT = Path('/mnt/v/masseffect/me1-sw2/out/t2127-replay-abi')
OUT.mkdir(parents=True, exist_ok=True)
libc = C.CDLL(None, use_errno=True)
libc.ptrace.restype = C.c_long
class Regs(C.Structure):
    _fields_ = [(n, C.c_ulonglong) for n in ('r15 r14 r13 r12 rbp rbx r11 r10 r9 r8 rax rcx rdx rsi rdi orig_rax rip cs eflags rsp ss fs_base gs_base ds es fs gs').split()]
def ptr(req, pid, addr=0, data=0):
    result = libc.ptrace(req, pid, C.c_void_p(addr), data)
    if result == -1 and C.get_errno():
        raise OSError(C.get_errno(), os.strerror(C.get_errno()))
    return result

pid = os.fork()
if pid == 0:
    os.chdir(OUT)
    fd = os.open(OUT/'replay.log', os.O_WRONLY|os.O_CREAT|os.O_TRUNC, 0o644)
    os.dup2(fd, 1); os.dup2(fd, 2)
    os.environ.update(SDL_VIDEODRIVER='x11', SDL_AUDIODRIVER='dummy', SDL_AUDIO_DRIVER='dummy', XDG_DATA_HOME='/tmp/me1-build/t2115/xdg', LP_NUM_THREADS='1')
    ptr(0, 0)
    os.execv('/tmp/me1-build/t2115/replay', ['replay','/mnt/v/masseffect/me1-sw2/out/jobdump/run-20261122-movie/flip_001.me1cap','0x55c20000'])
os.waitpid(pid, 0)
ptr(0x4200, pid, 0, 8 | 0x100000)  # TRACECLONE, EXITKILL
ptr(7, pid)
while True:
    tid, status = os.waitpid(-1, 0x40000000)
    if not os.WIFSTOPPED(status):
        if tid == pid:
            raise RuntimeError(f'replay exited before SIGSEGV: {status}')
        continue
    sig = os.WSTOPSIG(status)
    if sig == signal.SIGSEGV:
        regs = Regs(); ptr(12, tid, 0, C.byref(regs))
        maps = Path(f'/proc/{pid}/maps').read_text()
        (OUT/'maps.txt').write_text(maps)
        with open(f'/proc/{pid}/mem', 'rb', buffering=0) as mem:
            mem.seek(regs.rip); code = mem.read(32)
        result = dict(pid=pid, tid=tid, registers={n:hex(getattr(regs,n)) for n,_ in regs._fields_}, instruction_bytes=code.hex())
        (OUT/'fault.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result), flush=True)
        os.kill(pid, signal.SIGKILL)
        break
    ptr(7, tid, 0, 0 if sig in (signal.SIGTRAP, signal.SIGSTOP) else sig)
