"""Bounded all-thread capture for the SDK GDB (built without Python support)."""
import os,re,signal,subprocess,time
from pathlib import Path

FRAME_LIMIT=48

def budget(thread_count):
    # A capture deadline is independent of the fixed 120 s progress watchdog.
    return min(600,max(120,10*thread_count))

def commands(fibers):
    return ['set print frame-arguments none','set print entry-values no',
            'printf "T110_NATIVE_THREADS_BEGIN\\n"','info threads',
            'printf "T110_NATIVE_STACKS_BEGIN\\n"',
            'thread apply all bt '+str(FRAME_LIMIT),
            'printf "T110_NATIVE_STACKS_COMPLETE\\n"',
            'source '+str(fibers),'detach','printf "T110_GDB_DETACHED\\n"']

def coverage(text):
    def section(begin,end):
        return text.split(begin,1)[-1].split(end,1)[0] if begin in text and end in text else ''
    table=section('T110_NATIVE_THREADS_BEGIN','T110_NATIVE_STACKS_BEGIN')
    listed=set(re.findall(r'^\s*\*?\s*(\d+(?:\.\d+)?)\s+Thread\b',table,re.M))
    traces=section('T110_NATIVE_STACKS_BEGIN','T110_NATIVE_STACKS_COMPLETE')
    parts=re.split(r'^Thread (\d+(?:\.\d+)?) \(',traces,flags=re.M)
    frames={parts[i]:len(re.findall(r'^#\d+\s',parts[i+1],re.M)) for i in range(1,len(parts),2)}
    zero={parts[i] for i in range(1,len(parts),2) if re.search(r'^#0\s',parts[i+1],re.M)}
    missing=listed-zero
    markers=all(x in text for x in ['T110_NATIVE_THREADS_BEGIN','T110_NATIVE_STACKS_BEGIN',
        'T110_NATIVE_STACKS_COMPLETE','T84_STACK_CAPTURE_COMPLETE','T110_GDB_DETACHED'])
    return dict(complete=bool(listed) and not missing and listed==set(frames) and markers,
                listed_threads=sorted(listed,key=lambda x:tuple(map(int,x.split('.')))),
                captured_threads=sorted(zero,key=lambda x:tuple(map(int,x.split('.')))),
                missing_threads=sorted(missing),frame_counts=frames,frame_limit=FRAME_LIMIT,
                all_completion_markers=markers,
                scope='Every live target thread at the all-stop cut; up to 48 native frames each plus saved fiber contexts. Not unlimited unwind of translated trampoline frames.')

def finish(debugger,child,stacks,path):
    start=time.monotonic()
    try:count=len(list((Path('/proc')/str(child.pid)/'task').iterdir()))
    except OSError:count=1
    deadline=budget(count);timed_out=False
    if debugger.poll() is None and child.poll() is None:os.kill(child.pid,signal.SIGINT)
    try:debugger.wait(timeout=deadline)
    except subprocess.TimeoutExpired:
        timed_out=True;os.killpg(debugger.pid,signal.SIGKILL);debugger.wait()
    stacks.flush();os.fsync(stacks.fileno());synced=time.monotonic()
    data=coverage(Path(path).read_text(errors='replace'))
    data.update(gdb_rc=debugger.returncode,timed_out=timed_out,host_thread_count=count,
                timeout_seconds=deadline,capture_start=start,capture_end=synced,
                stacks_fsynced=True,qemu_still_alive=child.poll() is None)
    data['complete']=data['complete'] and debugger.returncode==0 and not timed_out
    return data
