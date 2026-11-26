#!/usr/bin/env python3
"""T257 / M3: first-touch census of the guest arena up to the logo screen (AArch64 host bench, qemu-aarch64).

  run.py fixture OUT [--wait-bank]   census unit checks under QEMU (inference path, I/O wrappers, threads)
  run.py build OUT                   host bench of the 19 sources with T257=1 (VC mock, paced audio, native threads)
  run.py game BUILD OUT [--control] [--wait-bank]
                                     runs to the logo marker under the exclusive QEMU reservation, then analyses
  run.py analyze BUILD OUT           re-analyses the snapshots of a game run

QEMU uses -cpu neoverse-n2: with -cpu max glibc selects the FEAT_MOPS memcpy/memset and QEMU 8.2 faults
internally ("QEMU internal SIGSEGV") when a CPY*/SET* instruction meets a protected page (the fixture records it).
"""
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import census  # noqa: E402

LOCK = Path('/home/icasula/qemu-bank.lock')
CORPUS = Path('/home/icasula/e1-t22-two-core-evidence/qemu-corpus')
IMAGE = Path('/home/icasula/e1-t22-two-core-game/guest_image.bin')
FILELIST = Path('/home/icasula/e1-t22-two-core-game/paced-build/filelist.txt')
ARTIFACTS = Path('/home/icasula/e2-t200-nro19')  # out/lift-gen, pd3-gen, codex-imports of the 19
CPU = 'neoverse-n2'
GUEST_SIZE = 0xE0000000
IMAGE_SIZE_EXPECTED = 41426944


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1 << 22), b''):
            h.update(block)
    return h.hexdigest()


def run(cmd, log, **kw):
    cmd = [str(c) for c in cmd]
    with open(log, 'w') as stream:
        r = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, **kw)
    assert r.returncode == 0, (cmd[:4], r.returncode, str(log))
    return cmd


def qemu_pids():
    pids = []
    for proc in Path('/proc').iterdir():
        if proc.name.isdigit() and int(proc.name) != os.getpid():
            try:
                exe = os.fsdecode((proc / 'cmdline').read_bytes().split(b'\0')[0])
            except OSError:
                continue
            if Path(exe).name.startswith('qemu-'):
                pids.append(int(proc.name))
    return pids


class Bank:
    """Exclusive QEMU reservation shared with the other executors (same protocol as T149/T175)."""

    def __init__(self, purpose, output, wait):
        self.stream = open(LOCK, 'a+')
        while True:
            try:
                fcntl.flock(self.stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not wait:
                    raise SystemExit('T257_BANK_BUSY ' + LOCK.read_text())
                print('T257_WAIT_BANK ' + LOCK.read_text().strip(), flush=True)
                time.sleep(30)
        while qemu_pids():
            if not wait:
                fcntl.flock(self.stream, fcntl.LOCK_UN)
                raise SystemExit('T257_QEMU_RUNNING %s' % qemu_pids())
            print('T257_WAIT_QEMU %s' % qemu_pids(), flush=True)
            time.sleep(30)
        self.stream.seek(0)
        text = self.stream.read().strip()
        before = json.loads(text) if text else {}
        assert before.get('owner') is None, before
        self.write(dict(owner='E1 T257', pid=os.getpid(), exclusive=True, purpose=purpose, output=str(output),
                        since=time.strftime('%Y-%m-%dT%H:%M:%S')))

    def write(self, data):
        self.stream.seek(0)
        self.stream.truncate()
        json.dump(data, self.stream)
        self.stream.flush()

    def release(self):
        self.write(dict(owner=None, status='released', previous_owner='E1 T257', pid=None, exclusive=False))
        fcntl.flock(self.stream, fcntl.LOCK_UN)
        self.stream.close()


# ---------------------------------------------------------------- fixture
def expect_fixture(rows):
    by = {r['page']: r for r in rows}
    want = {1: 'r', 2: 'w', 3: 'rw', 4: 'w', 5: 'w', 6: 'w', 7: 'r', 100: 'r', 101: 'w', 131: 'r'}
    want.update({p: 'rw' for p in range(8, 72)})
    want.update({p: 'w' for p in range(110, 126)})
    errors = []
    for page, kind in want.items():
        r = by.get(page)
        got = '' if r is None else ('r' if r['read'] else '') + ('w' if r['write'] else '')
        if got != kind:
            errors.append('page %d: want %s got %s' % (page, kind, got or '-'))
    cas = by.get(130)
    if not cas or not cas['write']:
        errors.append('page 130: CAS not recorded as a write')
    extra = sorted(set(by) - set(want) - {130})
    if extra:
        errors.append('untouched pages recorded: %s' % extra[:10])
    for page, ctx in ((5, ('ctx_w', 'io_read')), (6, ('ctx_w', 'io_read')), (7, ('ctx_r', 'io_write'))):
        if by.get(page, {}).get(ctx[0]) != ctx[1]:
            errors.append('page %d: context %s' % (page, by.get(page, {}).get(ctx[0])))
    return errors


def fixture(out):
    out.mkdir(parents=True, exist_ok=False)
    flags = ['-O2', '-g', '-Wall', '-Wextra', '-Werror', '-pthread', '-I' + str(ROOT / 'runtime/host'),
             '-I' + str(ROOT / 'runtime/switch/source')]
    cmds = [run(['aarch64-linux-gnu-gcc', *flags, '-c', ROOT / 'runtime/host/t257_page_census.c', '-o', out / 'census.o'], out / 'cc1.log'),
            run(['aarch64-linux-gnu-gcc', *flags, '-c', HERE / 'fixture.c', '-o', out / 'fixture.o'], out / 'cc2.log'),
            run(['aarch64-linux-gnu-gcc', '-static', '-pthread', '-Wl,--wrap=read,--wrap=write,--wrap=memset', out / 'fixture.o',
                 out / 'census.o', '-o', out / 'fixture'], out / 'ld.log')]
    (out / 'data.bin').write_bytes(hashlib.sha256(b'T257').digest() * 256)
    bank = Bank('fixture', out, '--wait-bank' in sys.argv)
    cases = []
    try:
        for cpu, no_esr, expect_ok, extra in ((CPU, '0', True, ''), (CPU, '1', True, ''), ('cortex-a76', '1', True, ''),
                                              ('max', '0', False, ''), (CPU, '0', False, 'zva')):
            d = out / ('%s-noesr%s%s' % (cpu, no_esr, '-' + extra if extra else ''))
            d.mkdir()
            env = dict(os.environ, T257_NO_ESR=no_esr)
            p = subprocess.run(['qemu-aarch64-static', '-cpu', cpu, out / 'fixture', d, out / 'data.bin'] + ([extra] if extra else []),
                               capture_output=True, text=True, env=env, timeout=60)
            (d / 'stdout').write_text(p.stdout)
            (d / 'stderr').write_text(p.stderr)
            case = dict(cpu=cpu, no_esr=no_esr, extra=extra, rc=p.returncode, stdout=p.stdout.strip().splitlines()[-1:],
                        stderr=p.stderr.strip().splitlines()[-1:])
            if (d / 'final.bin').exists() and expect_ok:
                header, rows = census.load(d / 'final.bin')
                case.update(header=header, errors=expect_fixture(rows))
            case['pass'] = (p.returncode == 0 and not case.get('errors')) if expect_ok else \
                (p.returncode != 0 and 'QEMU internal SIGSEGV' in p.stderr)
            case['expectation'] = 'census exact' if expect_ok else ('documents the QEMU 8.2 internal fault on DC ZVA' if extra
                                                                    else 'documents the QEMU 8.2 FEAT_MOPS internal fault with -cpu max')
            cases.append(case)
    finally:
        bank.release()
    result = dict(test='t257 fixture', qemu=subprocess.run(['qemu-aarch64-static', '--version'], capture_output=True,
                  text=True).stdout.splitlines()[0], commands=cmds, cases=cases, pass_=all(c['pass'] for c in cases))
    (out / 'fixture.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(pass_=result['pass_'], cases=[(c['cpu'], c['no_esr'], c['rc'], c['pass'], c.get('errors'))
                                                         for c in cases])))
    return 0 if result['pass_'] else 1


# ---------------------------------------------------------------- build
def build(out):
    out.mkdir(parents=True, exist_ok=False)
    b = out / 'build'
    b.mkdir()
    shutil.copyfile(FILELIST, b / 'filelist.txt')
    corpus = sorted(CORPUS.glob('*.o'))
    assert len(corpus) == 466, len(corpus)
    target = b / 'lift-host'
    cmd = ['make', '-C', ROOT / 'runtime/host', '-j4', 'all', 'BUILD=' + str(b), 'TARGET=' + str(target),
           'ARTIFACT_ROOT=' + str(ARTIFACTS), 'CORPUS=' + ' '.join(map(str, corpus)), 'VC_MOCK=1', 'OODLE=1', 'HEAP=1',
           'HOST_AUDIO_PACED=1', 'JOBDUMP=1', 'T257=1',
           'EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE']
    cmd = run(cmd, out / 'build.log')
    git = subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', ROOT, 'status', '--porcelain', '--', 'runtime', 'tests/t257_arena_pages'],
                           capture_output=True, text=True).stdout
    nm = subprocess.run(['aarch64-linux-gnu-nm', target], capture_output=True, text=True).stdout
    manifest = dict(binary=str(target), binary_sha256=sha(target), map=str(target) + '.map', source_head=git,
                    source_dirty=dirty.splitlines(), command=cmd, corpus=str(CORPUS), corpus_count=len(corpus),
                    image=str(IMAGE), image_sha256=sha(IMAGE), artifacts=str(ARTIFACTS),
                    census_linked=' t257_begin' in nm and ' __wrap_read' in nm and ' t257_before_flip' in nm,
                    guest_size=hex(GUEST_SIZE))
    assert manifest['census_linked'], 'census symbols missing'
    (out / 'build.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(binary=str(target), sha256=manifest['binary_sha256'])))
    return 0


# ---------------------------------------------------------------- game
FLIP = re.compile(r'RENDER_FLIP id=(\d+) buf=-?\d+ spans=(\d+) pkts=(\d+) draws=(\d+) dispatches=(\d+)')
FATAL = ('HOST_BLOCK_FAULT', 'HOST_INDIRECT_UNMAPPED', 'qemu: uncaught target signal', 'QEMU internal SIGSEGV',
         'T257_BEGIN_FAIL')


def game(build_dir, out, control):
    manifest = json.loads((build_dir / 'build.json').read_text())
    binary = Path(manifest['binary'])
    assert sha(binary) == manifest['binary_sha256']
    out.mkdir(parents=True, exist_ok=False)
    (out / 'jobdump').mkdir()
    env = ['ME1_ENTRY=0x80', 'ME1_YIELD_QUOTA=4096', 'ME1_HLE_LIMIT=0', 'ME1_STOP_AT_PLACEHOLDER=0', 'ME1_HEAP_ALLOC=1',
           'ME1_RENDER_STATS=1', 'ME1_FAST_HLE=1', 'ME1_FAST_TIER2=0', 'ME1_GUEST_IMAGE=' + str(IMAGE),
           'ME1_NATIVE_THREADS=1', 'ME1_JOBDUMP=' + ('0' if control else '1'), 'ME1_JOBDUMP_DIR=' + str(out / 'jobdump'),
           'ME1_JOBDUMP_FLIPS=999999999']
    if not control:
        env.append('T257_DIR=' + str(out))
    cmd = ['taskset', '-c', '0,1,2,3,4,5', 'qemu-aarch64-static', '-cpu', CPU]
    for e in env:
        cmd += ['-E', e]
    cmd.append(str(binary))
    bank = Bank('game control' if control else 'game census', out, '--wait-bank' in sys.argv)
    status, flips, done_at, mark, control_target, dumped = None, [], None, None, None, False
    start = time.monotonic()
    try:
        log = open(out / 'qemu.log', 'wb')
        proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=out, start_new_session=True)
        (out / 'command.json').write_text(json.dumps(dict(command=cmd, pid=proc.pid, binary_sha256=manifest['binary_sha256'],
                                                          control=control), indent=2) + '\n')
        pos, tail, last_flip_t = 0, b'', time.monotonic()
        while True:
            time.sleep(2)
            now = time.monotonic()
            with open(out / 'qemu.log', 'rb') as reader:
                reader.seek(pos)
                chunk = reader.read()
            pos += len(chunk)
            lines = (tail + chunk).split(b'\n')
            tail = lines.pop()
            for raw in lines:
                line = raw.decode('utf-8', 'replace')
                m = FLIP.search(line)
                if m:
                    flips.append(tuple(int(x) for x in m.groups()) + (round(now - start, 1),))
                    last_flip_t = now
                    if control and control_target is None and int(m.group(4)) >= 50:
                        mark = 'CONTROL_LOGO_FIRST flip=%s' % m.group(1)
                        control_target = int(m.group(1)) + 36
                    if control and control_target is not None and int(m.group(1)) >= control_target:
                        done_at = done_at or now
                if line.startswith('T257_MARK'):
                    mark = line.strip()
                if line.startswith('T257_DONE'):
                    done_at = now
                if line.startswith('JOBDUMP flip='):
                    dumped = True
                if any(t in line for t in FATAL):
                    status = status or 'FAULT: ' + line.strip()[:300]
            if proc.poll() is not None:
                status = status or 'EXITED rc=%s' % proc.returncode
                break
            if status:
                break
            if done_at and (control or dumped or now - done_at > 600):
                status = 'LOGO_TARGET_REACHED'
                break
            if now - last_flip_t > 240:
                status = 'STALL no RENDER_FLIP for 240 s'
                break
            if now - start > 1800:
                status = 'TIMEOUT 1800 s'
                break
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGINT)
            try:
                proc.wait(20)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
        log.close()
    finally:
        bank.release()
    last = flips[-1] if flips else None
    first_scene = next((f for f in flips if f[3] >= 50), None)
    run_info = dict(status=status, seconds=round(time.monotonic() - start, 1), control=control, mark=mark,
                    last_flip=last, first_scene_flip=first_scene, flips_seen=len(flips), cpu=CPU, jobdump=dumped,
                    flip_fields='id spans pkts draws dispatches seconds',
                    scene_flips=[f for f in flips if first_scene and first_scene[0] <= f[0] <= first_scene[0] + 36])
    (out / 'run.json').write_text(json.dumps(run_info, indent=2) + '\n')
    print(json.dumps({k: run_info[k] for k in ('status', 'seconds', 'mark', 'last_flip', 'first_scene_flip')}))
    if not control and ((out / 'logo_first.bin').exists() or (out / 'logo_target.bin').exists()):
        analyze(build_dir, out)
    return 0 if status == 'LOGO_TARGET_REACHED' else 1


# ---------------------------------------------------------------- analysis
REGIONS = [('image', 0, IMAGE_SIZE_EXPECTED), ('image_end_to_args', IMAGE_SIZE_EXPECTED, 0x2F00000),
           ('args_stack_tls', 0x2F00000, 0x3000000), ('0x03000000-0x10000000', 0x3000000, 0x10000000),
           ('0x10000000-0x40000000', 0x10000000, 0x40000000), ('direct_0x40000000-0xE0000000', 0x40000000, GUEST_SIZE)]


def summarize(header, rows, link):
    page = header['page_size']
    for r in rows:
        r['cat_r'] = census.classify(r, 'r', link) if r['read'] else None
        r['cat_w'] = census.classify(r, 'w', link) if r['write'] else None

    def count(pred):
        return sum(1 for r in rows if pred(r))
    kinds = {}
    for c in sorted({r['cat_r'] for r in rows if r['cat_r']} | {r['cat_w'] for r in rows if r['cat_w']}):
        kinds[c] = dict(first_read=count(lambda r: r['cat_r'] == c), first_write=count(lambda r: r['cat_w'] == c),
                        pages=count(lambda r: c in (r['cat_r'], r['cat_w'])))
    guest_any = count(lambda r: 'guest' in (r['cat_r'], r['cat_w']))
    behalf = {'guest', 'guest_libc', 'hle_heap', 'hle_io'}
    on_behalf = count(lambda r: bool(behalf & {r['cat_r'], r['cat_w']}))
    regions = []
    for name, lo, hi in REGIONS:
        sel = [r for r in rows if lo <= r['page'] * page < hi]
        regions.append(dict(region=name, start=hex(lo), end=hex(hi), touched=len(sel), read=sum(r['read'] for r in sel),
                            written=sum(r['write'] for r in sel), bytes=len(sel) * page))
    pages = {r['page'] for r in rows}
    gran = {}
    for size in (page, 0x10000, 0x200000):
        units = {p * page // size for p in pages}
        gran[hex(size)] = dict(units=len(units), bytes=len(units) * size)
    top = max(pages) * page + page if pages else 0
    return dict(page_size=page, arena_pages=header['pages'], arena_bytes=header['pages'] * page,
                touched_pages=len(rows), touched_bytes=len(rows) * page, read_pages=count(lambda r: r['read']),
                written_pages=count(lambda r: r['write']), read_only_pages=count(lambda r: r['read'] and not r['write']),
                write_only_pages=count(lambda r: r['write'] and not r['read']),
                pages_with_guest_first_access=guest_any,
                pages_first_touched_on_guest_behalf=on_behalf,
                pages_first_touched_only_by_other_hle_gpu_runtime=len(rows) - on_behalf,
                by_first_toucher=kinds, regions=regions, granularity=gran, highest_touched_offset=hex(top),
                faults=header['faults'], esr_seen=header['esr_seen'], esr_missing=header['esr_missing'],
                inferred_write_only=header['inferred_write_only'], snapshot_flip=header['flip'],
                census_ms=header['t_ns'] // 1000000)


def analyze(build_dir, out):
    manifest = json.loads((build_dir / 'build.json').read_text())
    link = census.LinkMap(manifest['map'])
    result = dict(task='T257', build=manifest, run=json.loads((out / 'run.json').read_text()), snapshots={})
    log = (out / 'qemu.log').read_text(errors='replace')
    result['census_lines'] = [l for l in log.splitlines() if l.startswith('T257_')][-40:]
    result['jobdump'] = [l for l in log.splitlines() if l.startswith('JOBDUMP')]
    for tag in ('logo_first', 'logo_target'):
        f = out / (tag + '.bin')
        if not f.exists():
            continue
        header, rows = census.load(f)
        s = summarize(header, rows, link)
        unknown = {}
        for r in rows:
            for k in ('r', 'w'):
                c = r.get('cat_' + k)
                if c and (c in ('unknown', 'libc') or c.startswith('other:')):
                    key = '%s pc=%s lr=%s' % (c, link.obj(r['pc_' + k]), link.obj(r['lr_' + k]))
                    unknown[key] = unknown.get(key, 0) + 1
        s['unattributed'] = dict(sorted(unknown.items(), key=lambda kv: -kv[1])[:20])
        result['snapshots'][tag] = s
    (out / 'census.json').write_text(json.dumps(result, indent=2) + '\n')
    for tag, s in result['snapshots'].items():
        print(tag, json.dumps({k: s[k] for k in ('snapshot_flip', 'touched_pages', 'read_pages', 'written_pages',
                                                 'pages_with_guest_first_access', 'by_first_toucher')}))
    return 0


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    mode = sys.argv[1]
    if mode == 'fixture':
        return fixture(Path(sys.argv[2]))
    if mode == 'build':
        return build(Path(sys.argv[2]))
    if mode == 'game':
        return game(Path(sys.argv[2]), Path(sys.argv[3]), '--control' in sys.argv)
    if mode == 'analyze':
        return analyze(Path(sys.argv[2]), Path(sys.argv[3]))
    raise SystemExit(__doc__)


if __name__ == '__main__':
    sys.exit(main())
