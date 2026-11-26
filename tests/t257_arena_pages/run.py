#!/usr/bin/env python3
"""T257 / M3: first-touch census of the guest arena up to the logo screen (AArch64 host bench, qemu-aarch64).

  run.py fixture OUT [--wait-bank]   census unit checks under QEMU (inference path, I/O wrappers, threads)
  run.py build OUT                   host bench of the 19 sources with T257=1 (VC mock, paced audio, native threads)
  run.py game BUILD OUT [--control] [--menu] [--wait-bank]
                                     runs to the logo marker (or, with --menu, presses OPTIONS and continues to the
                                     main menu marker) under the exclusive QEMU reservation, then analyses
  run.py game BUILD OUT --career [--wait-bank]
                                     continues past Start New Career; neutral input from Loading, generation-qualified video end marker
  run.py capture-fixture OUT          verifies diagnostic dumps preserve census permissions and counts
  run.py sequence-build OUT           compiles ordered PC replay against the exact T171 bank
  run.py sequence GAME OUT FLIP...    replays captures in order, presenting the final flip's SubmitFlip address
  run.py analyze BUILD OUT           re-analyses the snapshots of a game run
  run.py replay GAME FLIP OUT        renders the dumped flip on PC with the T171 replay (lavapipe)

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
           'EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE -DLIFT_LOADING_MEMORY']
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
SNAPSHOTS = ('logo_first', 'logo_target', 'menu_first', 'menu_target')
# T265: the pad route of run-20261121-menu2 (OPTIONS 0x8 held 0.6 s at t=20 s after the first pad read) repeated
# every 20 s, since the native-thread bench reaches the logo screen at a different pad-clock time; OPTIONS
# pulses before the prompt only skip intro frames, and the census stops 37 flips after the menu opens.
MENU_PAD_SCRIPT = '+'.join('%d-%d.6:0x8' % (t, t) for t in range(20, 601, 20))
FATAL = ('HOST_BLOCK_FAULT', 'HOST_INDIRECT_UNMAPPED', 'qemu: uncaught target signal', 'QEMU internal SIGSEGV',
         'T257_BEGIN_FAIL')


def game(build_dir, out, control, menu=False):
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
    if '--career' in sys.argv:
        env.append('T267_CAREER=1')
    if menu:
        env += ['T257_STAGE=menu', 'ME1_PAD_SCRIPT=' + MENU_PAD_SCRIPT]
    cmd = ['taskset', '-c', '0,1,2,3,4,5', 'qemu-aarch64-static', '-cpu', CPU]
    for e in env:
        cmd += ['-E', e]
    cmd.append(str(binary))
    bank = Bank('game control' if control else 'game census', out, '--wait-bank' in sys.argv)
    status, flips, done_at, mark, control_target, dumped, control_logo = None, [], None, None, None, False, None
    dumped_flips, done_flip = set(), None
    timeout_requested_at = None
    wall_limit = int(os.environ.get("T267_WALL_LIMIT", "2400" if "--career" in sys.argv else "1800"))
    pad_lines = []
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
                    fid, draws, disp = int(m.group(1)), int(m.group(4)), int(m.group(5))
                    if control and control_logo is None and draws >= 50:
                        mark = 'CONTROL_LOGO_FIRST flip=%d' % fid
                        control_logo = fid
                        control_target = None if menu else fid + 36
                    elif control and menu and control_logo and control_target is None and draws >= 30 and disp <= 24:
                        mark = 'CONTROL_MENU_FIRST flip=%d' % fid
                        control_target = fid + 37
                    if control and control_target is not None and fid >= control_target:
                        done_at = done_at or now
                if line.startswith(('T257_MARK','T267_POST_VIDEO')):
                    mark = line.strip()
                if line.startswith('PAD_SCRIPT'):
                    pad_lines.append((line.strip(), len(flips) and flips[-1][0], round(now - start, 1)))
                if line.startswith('T257_DONE'):
                    done_at = now
                    ids = re.findall(r'(?<![a-z_])(?:flip|logo_target|menu_target)=(\d+)', line)
                    done_flip = int(ids[-1]) if ids else None
                if line.startswith('JOBDUMP flip='):
                    dumped = True
                    dm = re.search(r'JOBDUMP flip=(\d+) OK',line)
                    if dm:
                        dumped_flips.add(int(dm.group(1)))
                if any(t in line for t in FATAL):
                    status = status or 'FAULT: ' + line.strip()[:300]
            if proc.poll() is not None:
                status = status or 'EXITED rc=%s' % proc.returncode
                break
            if status:
                break
            if done_at and (control or done_flip in dumped_flips or now - done_at > 600):
                status = 'LOGO_TARGET_REACHED' if control or done_flip in dumped_flips else 'TARGET_DUMP_TIMEOUT'
                break
            if now - last_flip_t > 240:
                status = 'STALL no RENDER_FLIP for 240 s'
                break
            if now - start > wall_limit:
                if '--career' in sys.argv and timeout_requested_at is None:
                    (out / 'stop-request').touch()
                    timeout_requested_at = now
                elif '--career' not in sys.argv or now - timeout_requested_at > 120:
                    status = 'TIMEOUT %d s (final capture unavailable)' % wall_limit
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
    menu_first = next((f for f in flips if first_scene and f[0] > first_scene[0] and f[3] >= 30 and f[4] <= 24), None)
    if status == 'LOGO_TARGET_REACHED' and menu:
        if b'T257_DONE loading_memory ' in (out/'qemu.log').read_bytes():
            status = 'LOADING_SAMPLE_REACHED'
        else:
            status = ('CAREER_TIMEOUT_CAPTURED' if timeout_requested_at else 'POST_VIDEO_REACHED') if '--career' in sys.argv else 'MENU_TARGET_REACHED'
    run_info = dict(status=status, seconds=round(time.monotonic() - start, 1), control=control, menu=menu, career='--career' in sys.argv, mark=mark,
                    last_flip=last, first_scene_flip=first_scene, menu_first_flip=menu_first, flips_seen=len(flips),
                    wall_limit=wall_limit, timeout_requested_at=timeout_requested_at, cpu=CPU, jobdump=dumped, pad_script=MENU_PAD_SCRIPT if menu else None, pad_events=pad_lines,
                    flip_fields='id spans pkts draws dispatches seconds',
                    scene_flips=[f for f in flips if first_scene and first_scene[0] <= f[0] <= first_scene[0] + 36],
                    menu_flips=[f for f in flips if menu_first and menu_first[0] <= f[0] <= menu_first[0] + 37])
    final_log = (out / 'qemu.log').read_text(errors='replace').splitlines()
    run_info['video_events'] = [l for l in final_log if l.startswith(('T267_', 'LIFT_NATIVE_PROGRESS')) and
                                (l.startswith('T267_') or 'event=done' in l)]
    run_info['thread_states'] = [l for l in final_log if l.startswith(('HOST_THREAD_STATE','LIFT_NATIVE_START'))][-100:]
    run_info['io_tail'] = ['\n'.join(final_log[i:i+8]) for i,l in enumerate(final_log) if l.startswith('[fios]')][-24:]
    run_info['bink_frame_counter'] = 'unavailable; lifecycle events are not a frame counter'
    (out / 'run.json').write_text(json.dumps(run_info, indent=2) + '\n')
    print(json.dumps({k: run_info[k] for k in ('status', 'seconds', 'mark', 'last_flip', 'first_scene_flip', 'menu_first_flip')}))
    if not control and any((out / (t + '.bin')).exists() for t in SNAPSHOTS):
        analyze(build_dir, out)
    return 0 if status in ('LOGO_TARGET_REACHED', 'MENU_TARGET_REACHED', 'CAREER_LIMIT_REACHED', 'POST_VIDEO_REACHED', 'LOADING_SAMPLE_REACHED') else 1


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
    for tag in (*SNAPSHOTS, *sorted(p.stem for p in out.glob('career_*.bin'))):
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


# ---------------------------------------------------------------- frame replay (T171 PC bank, lavapipe)
REPLAY = Path('/home/icasula/e3-t171-bank/replay')
REPLAY_CACHE = Path('/home/icasula/e3-t264-evidence/shader-cache')


def last_color0_base(capture):
    """Last CB_COLOR0_BASE (context reg 0x318, SET_CONTEXT_REG 0x69) written by the captured DCB, following
    INDIRECT_BUFFER (0x3F) to depth 4: the image the frame's final pass renders into."""
    import struct
    with open(capture, 'rb') as f:
        magic0, magic1, version, spans, nranges, _ = struct.unpack('<6I', f.read(24))
        assert (magic0, magic1, version) == (0x4631454d, 0x454d4152, 1), 'not a ME1FRAME v1 capture'
        submits = [struct.unpack('<4Q', f.read(32))[:2] for _ in range(spans)]
        ranges = []
        for _ in range(nranges):
            addr, size = struct.unpack('<2Q', f.read(16))
            ranges.append((addr, size, f.tell()))
            f.seek(size, 1)

        def read(addr, size):
            for base, length, off in ranges:
                if base <= addr and addr + size <= base + length:
                    f.seek(off + addr - base)
                    return f.read(size)
            return None
        found = []

        def walk(addr, size, depth):
            data = read(addr, size) if depth <= 4 else None
            if data is None:
                return
            words = struct.unpack('<%dI' % (len(data) // 4), data[:len(data) // 4 * 4])
            i = 0
            while i < len(words):
                h = words[i]
                kind = h >> 30
                if kind == 2:
                    i += 1
                    continue
                if kind != 3:
                    return
                op, n = (h >> 8) & 0xff, ((h >> 16) & 0x3fff) + 1
                body = words[i + 1:i + 1 + n]
                if op == 0x69 and body and body[0] <= 0x318 < body[0] + len(body) - 1:
                    found.append(body[1 + 0x318 - body[0]] << 8)
                elif op == 0x3F and len(body) >= 3:
                    walk(body[0] | ((body[1] & 0xffff) << 32), (body[2] & 0xfffff) * 4, depth + 1)
                i += 1 + n
        for addr, size in submits:
            walk(addr, size, 0)
    assert found, 'no CB_COLOR0_BASE in the captured DCB'
    return found[-1]


def replay(game_dir, flip, out):
    """Renders the JOBDUMP of `flip` with the T171 replay (same environment as T264) into OUT/present-0.png."""
    out.mkdir(parents=True, exist_ok=False)
    capture = game_dir / 'jobdump' / ('flip_%03d.me1cap' % flip)
    log = (game_dir / 'qemu.log').read_text(errors='replace')
    m = re.search(r'SubmitFlip n=0x%x\n\s+buf=0x([0-9a-f]+)\n\s+addr=0x([0-9a-f]+)' % flip, log)
    address = hex(last_color0_base(capture))
    manifest = dict(capture=str(capture), sha256=sha(capture), bytes=capture.stat().st_size,
                    presentation=dict(source='SubmitFlip display registration; replay argument selects final CB_COLOR0_BASE',
                                      submit_flip=('n=0x%x buf=%s addr=0x%s' % (flip, m.group(1), m.group(2))) if m else None,
                                      flip=flip, address=int(m.group(2), 16) if m else int(address, 16), width=1920, height=1080, pitch=1920,
                                      pixel_format=0x80000000))
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    env = dict(ME1_T8_CACHE_DIR=str(REPLAY_CACHE), VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',
               LP_NUM_THREADS='1', SDL_AUDIO_DRIVER='dummy', SDL_VIDEODRIVER='x11', XDG_DATA_HOME=str(out / 'userdata'))
    argv = ['xvfb-run', '-a', str(REPLAY), str(out / 'manifest.json'), address]
    (out / 'command.json').write_text(json.dumps(dict(argv=argv, cwd=str(out), environment=env,
                                                      replay_sha256=sha(REPLAY)), indent=2) + '\n')
    (out / 'userdata').mkdir()
    with open(out / 'run.log', 'w') as stream:
        p = subprocess.run(argv, cwd=out, env=dict(os.environ, **env), stdout=stream, stderr=subprocess.STDOUT, timeout=600)
    pngs = sorted(out.glob('present-*.png'))
    result = dict(flip=flip, rc=p.returncode, address=address, capture_sha256=manifest['sha256'],
                  pngs={x.name: sha(x) for x in pngs})
    (out / 'replay.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return p.returncode


def capture_fixture(out):
    out.mkdir(parents=True, exist_ok=False)
    cmd = ['aarch64-linux-gnu-gcc', '-O2', '-static', '-pthread', '-ffunction-sections', '-fdata-sections',
           '-Wl,--gc-sections', '-DME1_HOST_BENCH', '-DME1_JOBDUMP', '-I' + str(ROOT / 'runtime/host'),
           '-I' + str(ROOT / 'runtime/switch/source'), HERE / 't267_capture_fixture.c',
           ROOT / 'runtime/host/t257_page_census.c', '-o', out / 'fixture']
    run(cmd, out / 'build.log')
    bank = Bank('T267 capture fixture', out, '--wait-bank' in sys.argv)
    try:
        run(['qemu-aarch64-static', '-cpu', CPU, out / 'fixture', out], out / 'qemu.log')
    finally:
        bank.release()
    import struct
    data = (out / 'flip_001.me1cap').read_bytes()
    header = struct.unpack_from('<6I',data)
    off = 24 + header[3] * 32
    addr, size = struct.unpack_from('<2Q',data,off)
    assert header[4] == 1 and addr == 0 and size == 1 << 20 and data[off+16+8192] == 42
    log = (out / 'qemu.log').read_text()
    assert 'T267_VIDEO_ENDED next_flip=104' in log and log.count('T267_VIDEO_ENDED') == 1
    assert 'T267_POST_VIDEO first=105 confirmed=107 target=108' in log
    return 0


def sequence_build(out):
    out.mkdir(parents=True, exist_ok=False)
    commands = dict(json.loads(Path('/home/icasula/e3-t171-bank/pc-commands.json').read_text()))
    substitutions = {'/home/icasula/e3-t171-bank/main.cpp': str(HERE / 't267_sequence.cpp'),
                     '/home/icasula/e3-t171-bank/main.o': str(out / 'main.o'),
                     '/home/icasula/e3-t171-bank/replay': str(out / 'replay')}
    result = {}
    for name in ('main', 'link'):
        cmd = [substitutions.get(x, x) for x in commands[name]]
        run(cmd, out / (name + '.log'), cwd='/home/icasula/e3-t5-f952-20261123/build')
        result[name] = cmd
    (out / 'commands.json').write_text(json.dumps(result, indent=2) + '\n')
    return 0


def display_rgb(raw_path, info_path, out):
    """Encode the display RGB channels of the GPU BGRA readback; video output ignores its alpha channel."""
    import struct
    import zlib
    info = json.loads(info_path.read_text())
    assert info['format'] == 50, info  # VK_FORMAT_B8G8R8A8_SRGB, T171 readback
    w, h = info['width'], info['height']
    raw = raw_path.read_bytes()
    assert len(raw) == w * h * 4
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
    scan = b''.join(b'\0' + rgb[y*w*3:(y+1)*w*3] for y in range(h))
    def chunk(tag, data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    out.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0)) +
                    chunk(b'IDAT',zlib.compress(scan,6)) + chunk(b'IEND',b''))
    return dict(source=str(raw_path), raw_sha256=sha(raw_path), rgb_png_sha256=sha(out),
                conversion='GPU BGRA sRGB format 50 to display RGB; alpha ignored, no RGB modification')


def sequence(game_dir, out, flips):
    out.mkdir(parents=True, exist_ok=False)
    log = (game_dir / 'qemu.log').read_text(errors='replace')
    m = re.search(r'SubmitFlip n=0x%x\n\s+buf=0x([0-9a-f]+)\n\s+addr=0x([0-9a-f]+)' % flips[-1], log)
    assert m, 'missing final SubmitFlip address'
    address = '0x' + m.group(2)
    captures = [game_dir / 'jobdump' / ('flip_%03d.me1cap' % f) for f in flips]
    for p in captures:
        assert p.exists(), p
    manifest = dict(captures=list(map(str, captures)),
                    presentation=dict(address=int(address,16), width=1920, height=1080, pitch=1920, pixel_format=0x80000000))
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    binary = Path(os.environ.get('T267_SEQUENCE_REPLAY', '/home/icasula/e1-t267-work/sequence-build/replay'))
    env = dict(ME1_T8_CACHE_DIR=str(REPLAY_CACHE), VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',
               LP_NUM_THREADS='1', SDL_AUDIO_DRIVER='dummy', SDL_VIDEODRIVER='x11', XDG_DATA_HOME=str(out / 'userdata'))
    (out / 'userdata').mkdir()
    cmd = ['xvfb-run','-a', str(binary), str(out / 'manifest.json'), address]
    (out / 'command.json').write_text(json.dumps(dict(argv=cmd, environment=env, binary_sha256=sha(binary),
        captures={str(p):sha(p) for p in captures}),indent=2)+'\n')
    with open(out / 'run.log','w') as stream:
        proc = subprocess.run(cmd,cwd=out,env=dict(os.environ,**env),stdout=stream,stderr=subprocess.STDOUT,timeout=600)
    display = {}
    for p in sorted(out.glob('present-*.rgba')):
        display[p.stem] = display_rgb(p,p.with_suffix('.json'),out / (p.stem + '-rgb.png'))
    final = out / ('present-%d.png' % (len(flips) - 1))
    if final.exists():
        shutil.copyfile(final, out / 'final-present-0.png')
        shutil.copyfile(final.with_suffix('.rgba'), out / 'final-present-0.rgba')
        shutil.copyfile(out / (final.stem + '-rgb.png'), out / 'final-present-0-rgb.png')
    result = dict(rc=proc.returncode, flips=flips, presented_address=address, display=display,
                  pngs={p.name:sha(p) for p in sorted(out.glob('present-*.png'))})
    (out / 'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    return proc.returncode


def loading_memory_fixture(out):
    out.mkdir(parents=True, exist_ok=False)
    binary=out / 'fixture'
    command=['aarch64-linux-gnu-gcc','-O2','-static','-Wall','-Wextra','-Werror',
             '-DME1_HOST_BENCH','-DLIFT_LOADING_MEMORY',
             '-I'+str(ROOT/'runtime/host'),'-I'+str(ROOT/'runtime/switch/source'),
             HERE/'loading_memory_fixture.c',ROOT/'runtime/switch/source/lift_heap_core.c',
             ROOT/'runtime/switch/source/lift_hle_oodle.c','-o',binary]
    command=run(command,out/'build.log')
    bank=Bank('Loading allocator accounting fixture',out,'--wait-bank' in sys.argv)
    try:
        argv=run(['qemu-aarch64-static','-cpu',CPU,binary],out/'qemu.log')
    finally:
        bank.release()
    assert 'LOADING_MEMORY_FIXTURE PASS' in (out/'qemu.log').read_text()
    (out/'result.json').write_text(json.dumps(dict(pass_=True,build=command,run=argv,
         binary_sha256=sha(binary)),indent=2)+'\n')
    return 0


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    mode = sys.argv[1]
    if mode == 'loading-memory-fixture':
        return loading_memory_fixture(Path(sys.argv[2]))
    if mode == 'capture-fixture':
        return capture_fixture(Path(sys.argv[2]))
    if mode == 'sequence-build':
        return sequence_build(Path(sys.argv[2]))
    if mode == 'sequence':
        return sequence(Path(sys.argv[2]),Path(sys.argv[3]),list(map(int,sys.argv[4:])))
    if mode == 'fixture':
        return fixture(Path(sys.argv[2]))
    if mode == 'build':
        return build(Path(sys.argv[2]))
    if mode == 'game':
        return game(Path(sys.argv[2]), Path(sys.argv[3]), '--control' in sys.argv, '--menu' in sys.argv or '--career' in sys.argv)
    if mode == 'analyze':
        return analyze(Path(sys.argv[2]), Path(sys.argv[3]))
    if mode == 'replay':
        return replay(Path(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]))
    raise SystemExit(__doc__)


if __name__ == '__main__':
    sys.exit(main())
