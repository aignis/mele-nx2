#!/usr/bin/env python3
"""T249 M1 bank. No guest/seeds. Real lavapipe Vulkan, VMA 4 MiB heap limit,
timeline semaphore and vkFreeMemory interception; exact emitted pop/DeleteBuffer
bodies; production CreateWithRetry and T196 oom_retry record.

Cases (each repeated --repeat times):
  control   M1 compiled out, retirement in the same unsubmitted tick -> -2
  same_tick M1: flush, wait, drain, retry -> 0, 1 MiB returned, contents kept
  blocked   GPU gated: wait times out inside the deadline, retry -2, clean exit
  young     retirement of the current draw is kept (re-deferred), retry -2
  callback  OOM inside a deferred callback: no wait/pop, immediate -2
  bound     vertex state recorded: no flush, already-submitted tick drained -> 0
"""
import argparse, json, os, re, subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--overlay', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
p.add_argument('--repeat', type=int, default=5)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=False)
r = Path(__file__).resolve().parents[3]
d = r / 'renderer/switch_videocore/diagnostics'
u = Path('/home/icasula/e3-t5-f952-20261123/upstream')
v = a.overlay / 'src/video_core'
cache = (v / 'buffer_cache/buffer_cache.cpp').read_text()
sched = (v / 'renderer_vulkan/vk_scheduler.cpp').read_text()
tex = (v / 'texture_cache/texture_cache.cpp').read_text()
buf = (v / 'buffer_cache/buffer.cpp').read_text()
pop = re.search(r'void Scheduler::PopPendingOperations\(\) \{.*?\n}', sched, re.S)[0]
delete = re.search(r'void BufferCache::DeleteBuffer\(BufferId buffer_id\) \{.*?\n}', cache, re.S)[0]
submit = re.search(r'void Scheduler::SubmitExecution\(SubmitInfo& info\) \{.*?\n}', sched, re.S)[0]
# Static gates on the emitted Switch sources (the fixture cannot run these bodies).
assert 'T249::OnPop();' in pop and 'T249::CallbackScope' in pop
assert submit.index('T249::SubmitScope') < submit.index('PopPendingOperations();')
assert 'T249::CallbackScope callback_scope;\n        op.callback();' in sched
assert 'T249::KeepYoung(epoch)' in delete and 'T249::KeepYoung(epoch)' in tex
bvb = re.search(r'void BufferCache::BindVertexBuffers\(.*?\n}', cache, re.S)[0]
assert bvb.index('T249::OnVertexStateRecorded();') < bvb.index('setVertexInputEXT') < bvb.index('ObtainBuffer(')
assert buf.index('T249SchedulerScope t249_scope{scheduler};') < buf.index('buffer.Create(buffer_ci, usage, &alloc_info);')
assert 'T249::CreateWithRetry(t249_scheduler' in buf and buf.count('t196_vma_end(') == 1
src = (r / 'renderer/switch_videocore/tests/t249_oom_fixture.cpp').read_text()
src = src.replace('// POP_BODY', pop).replace('// DELETE_BODY', delete)
(a.output / 'driver.cpp').write_text(src)
flags = ['-std=c++20', '-O2', '-pthread', '-Wall', '-I' + str(d), '-I' + str(r / 'runtime/switch/source'),
         '-I' + str(u / 'externals/vma/include'), '-I' + str(u / 'externals/vulkan-headers/include')]
subprocess.run(['cc', '-std=c11', '-O2', '-c', str(r / 'runtime/switch/source/lift_session.c'), '-o',
                str(a.output / 'session.o')], check=True)
commands = []
for enabled in [0, 1]:
    cmd = ['c++', *flags, '-DT249_OOM_RETRY=' + str(enabled), str(a.output / 'driver.cpp'),
           str(d / 't196_buffer_diag.cpp'), str(a.output / 'session.o'), '-lvulkan', '-o', str(a.output / f'driver-{enabled}')]
    commands.append(cmd)
    with (a.output / f'compile-{enabled}.log').open('w') as f:
        subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, check=True)
env = dict(os.environ)
icds = sorted(Path('/usr/share/vulkan/icd.d').glob('lvp*.json'))
assert icds
env['VK_ICD_FILENAMES'] = str(icds[0])
cases = [('control', 0), ('same_tick', 1), ('blocked', 1), ('young', 1), ('callback', 1), ('bound', 1)]
rows = []
for repeat in range(a.repeat):
    for mode, enabled in cases:
        directory = a.output / f'{mode}-{repeat}'
        directory.mkdir()
        proc = subprocess.run([str(a.output / f'driver-{enabled}'), str(directory), '4', mode], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, env=env, timeout=60)
        (directory / 'run.log').write_text(proc.stdout)
        assert proc.returncode == 0, (mode, proc.stdout[-2000:])
        line = next(l for l in proc.stdout.splitlines() if l.startswith('RESULT '))
        row = {k: (int(x) if re.fullmatch(r'-?\d+', x) else x) for k, x in re.findall(r'(\w+)=(\S+)', line)}
        trace = next(directory.rglob('t8-buffer.log')).read_text()
        rec = [dict(re.findall(r'(\w+)=(\S+)', l)) for l in trace.splitlines() if 'event=oom_retry' in l]
        row['oom_retry'] = rec
        assert row['errors'] == 0 and row['contents'] == 1, row
        if mode == 'control':
            assert row['result'] == -2 and not rec and row['returned'] == 0
        elif mode == 'same_tick':
            assert row['result'] == 0 and row['returned'] == 1048576 and row['flushes'] == 1, row
            x = rec[0]
            assert len(rec) == 1 and x['first'] == '-2' and x['retry'] == '0' and x['flushed'] == '1' and x['wait'] == '0'
            assert int(x['returned_to_driver']) == 1048576 and int(x['suballocations_freed']) == 1 and x['target_tick'] == str(row['retire_tick'])
        elif mode == 'blocked':
            x = rec[0]
            assert row['result'] == -2 and row['returned'] == 0 and x['wait'] == '2' and x['flushed'] == '1', row
            assert int(x['deadline_ns']) <= int(x['wait_ns']) < int(x['deadline_ns']) + 10**9
            assert int(x['returned_to_driver']) == 0 and 'event=oom_retry' in trace
        elif mode == 'young':
            x = rec[0]
            assert row['result'] == -2 and row['old_alive_after_m1'] == 1 and x['kept_young'] == '1' and x['wait'] == '0', row
        elif mode == 'callback':
            x = rec[0]
            assert row['result'] == -2 and x['skipped'] == '1' and row['attempts'] == 0, row
        elif mode == 'bound':
            x = rec[0]
            assert row['result'] == 0 and row['flushes'] == 0 and row['cpu_advanced'] == 0 and x['flushed'] == '0', row
            assert int(x['returned_to_driver']) == 1048576
        rows.append(row)
summary = {}
for mode, _ in cases:
    rs = [x for x in rows if x['mode'] == mode]
    summary[mode] = {'runs': len(rs), 'result': sorted({x['result'] for x in rs}), 'returned': sorted({x['returned'] for x in rs}),
                     'elapsed_ns_max': max(x['elapsed_ns'] for x in rs),
                     'oom_retry': rs[0]['oom_retry'][0] if rs[0]['oom_retry'] else None}
out = {'scope': 'native lavapipe Vulkan/VMA fixture, 4 MiB heap limit; exact emitted PopPendingOperations/DeleteBuffer; production CreateWithRetry/T196 record; no guest replay',
       'deadline_ns': 500000000, 'repeat': a.repeat, 'commands': commands, 'summary': summary, 'runs': rows}
(a.output / 'results.json').write_text(json.dumps(out, indent=2) + '\n')
print(json.dumps(summary, indent=2))
print('PASS T249 M1: same-tick recovery, blocked-GPU bounded exit, young/callback/bound safety', flush=True)
