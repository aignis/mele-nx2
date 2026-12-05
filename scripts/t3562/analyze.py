"""Reproduce T3562 using preserved originals and the exact T3264 ELF; no build/FTP.
Run in Ubuntu: python3 scripts/t3562/analyze.py --root /mnt/v/masseffect/me1-sw2
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', type=Path, required=True)
    args = ap.parse_args()
    root = args.root
    out = root / 'out/t3562'
    out.mkdir(exist_ok=True)
    def local(s):
        s = s.replace('\\', '/')
        if s.lower().startswith('v:/masseffect/me1-sw2/'):
            s = s[len('v:/masseffect/me1-sw2/'):]
        if s.startswith('/mnt/v/masseffect/me1-sw2/'):
            s = s[len('/mnt/v/masseffect/me1-sw2/'):]
        return root / s
    def load(s):
        return json.loads((root / s).read_text(encoding='utf-8-sig'))
    def verify_manifest(s, run):
        entries = []
        for entry in load(s)['files']:
            p = local(entry['local'])
            if run not in str(p):
                continue
            actual = sha(p)
            assert actual == entry['sha256'], (str(p), 'hash mismatch')
            assert p.stat().st_size == entry['bytes'], (str(p), 'size mismatch')
            entries.append(dict(path=str(p.relative_to(root)), name=p.name,
                                bytes=p.stat().st_size, sha256=actual))
        assert entries
        return entries
    run = '950a732ea91cf6ba5c5aae38a816dbc8'
    current = root / 'out/t3555/collection/trees/0' / run
    old = root / 'out/t3432/T3264/65178eb6e6ade5d7d99832f2025fa575' / run
    now_files = verify_manifest('out/t3555/manifest.sha256.json', run)
    old_files = verify_manifest('out/t3432/T3264/manifest.sha256.json', run)
    originals = {}
    for e in load('out/t3264/delivery.json')['files']:
        p = local(e['path'])
        assert sha(p) == e['sha256'], (p, 'T3264 hash mismatch')
        originals[p.name] = dict(path=str(p.relative_to(root)), bytes=p.stat().st_size, sha256=sha(p))
    elf = root / originals['switch.elf']['path']
    prefix = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
    def tool(name, *argv):
        return subprocess.check_output([prefix + name, *map(str, argv)], text=True)
    symbols = tool('nm', '-n', elf)
    anchor_symbol = re.search(r'^([0-9a-f]+) T lift_terminal_record$', symbols, re.M)
    assert anchor_symbol
    lines = (current / 'terminal.log').read_text().splitlines()
    terminal = lines[-1]
    assert 'event=svcBreak' in terminal
    anchor = int(re.search(r' anchor=(0x[0-9a-f]+)', terminal)[1], 16)
    caller = int(re.search(r' d=(0x[0-9a-f]+)', terminal)[1], 16)
    base = anchor - int(anchor_symbol[1], 16)
    pc = caller - base
    assert base == 0x8000000 and pc == 0x6ce7254
    addresses = tool('addr2line', '-C', '-f', '-e', elf, hex(pc), hex(pc-4), '0x6ce6908')
    assembly = tool('objdump', '-d', '--start-address=0x6ce71e0', '--stop-address=0x6ce72a4', elf)
    wrapper = tool('objdump', '-d', '--start-address=0x650fc40', '--stop-address=0x650fcd0', elf)
    assert '<mutexLock>' in assembly and '<svcArbitrateLock>' in assembly and '<__wrap_svcBreak>' in assembly
    assert 'cbz\tw0, 6ce725c' in assembly
    (out / 'symbolication.txt').write_text(addresses + '\n' + assembly + '\n' + wrapper)
    def evidence(directory, name, pattern, last=False):
        rows = [dict(line=n, text=line) for n, line in enumerate((directory/name).read_text(errors='replace').splitlines(), 1)
                if re.search(pattern, line)]
        return rows[-1:] if last else rows
    previous_by_name = {f['name']:f for f in old_files}
    differences = [dict(name=f['name'], current_sha256=f['sha256'],
                        previous_sha256=previous_by_name.get(f['name'], {}).get('sha256'),
                        equal=f['sha256']==previous_by_name.get(f['name'], {}).get('sha256')) for f in now_files]
    result = dict(task='T3562', status='ABORT_SITE_PROVEN_ROOT_CAUSE_INCOMPLETE',
        inputs=dict(current_manifest='out/t3555/manifest.sha256.json', old_manifest='out/t3432/T3264/manifest.sha256.json',
                    current_files=now_files, old_files=old_files, artifacts=originals),
        attempt_identity=dict(build='65178eb6e6ade5d7d99832f2025fa575', run=run,
             warning='Build/run identifiers collide; distinguish attempts by content hashes and local collection path.', differences=differences),
        symbolication=dict(anchor_runtime=hex(anchor), anchor_elf=hex(int(anchor_symbol[1],16)), load_bias=hex(base),
             runtime_return=hex(caller), elf_return=hex(pc), elf_call=hex(pc-4),
             function='mutexLock', source='/build/libounce/src/libounce/nx/source/kernel/mutex.c:60',
             disassembly='out/t3562/symbolication.txt', terminal=dict(line=len(lines), text=terminal)),
        conclusion='mutexLock calls svcArbitrateLock at ELF 0x6ce722c; nonzero w0 falls through to svcBreak(1,0,0) at 0x6ce7250. d is its return address, not a faulting instruction or mutex pointer.',
        thread='Terminal tid=7682 slot=4 generation=6; no role/name established by the collected logs.',
        progress=dict(cache=evidence(current,'session.partial',r'phase=CACHE_PREP phase=complete',True),
             upstream_last=evidence(current,'t8-upstream.log',r'.',True),
             first_error=evidence(current,'t8-upstream.log',r'\[error\]|\[critical\]')[:1],
             workers=evidence(current,'terminal.log',r'event=worker_return'),
             old_same_layer_error=evidence(old,'t8-upstream.log',r'Failed to query layer properties'),
             old_done=evidence(old,'session.json',r'OFF_BENCH.*DONE') if (old/'session.json').exists() else [],
             old_run_end=evidence(old,'t8-telemetry.log',r'^RUN_END'),
             current_run_end=evidence(current,'t8-telemetry.log',r'^RUN_END')),
        missing=['svcArbitrateLock Result before w0 is overwritten with BreakReason=1',
                 'mutex address/state and owner/requester handles at arbitration',
                 'caller/backtrace above mutexLock and role of slot=4 generation=6',
                 'No ME1 exception dump available in E4 delivery; terminal.result=0 is inactive HLE context, not arbitration Result'],
        limits=['CACHE_PREP complete=252/252 is successful cache progress, not proof it caused the mutex abort.',
                'worker_return events precede abort but do not prove causation or identify mutex owner.',
                'No evidence connects this abort to the overlay clock defect; T3557 recomposition does not prove a runtime fix.',
                'No recompilation, runtime changes or physical test requested; runtime repair belongs to E1.'])
    map_lines = (root / 'out/t3264/switch.map').read_text().splitlines()
    result['symbolication']['map_entries'] = [dict(line=n, text=line) for n, line in enumerate(map_lines, 1)
        if '0x000000000650e700' in line or '0x0000000006ce71e0' in line or '0x0000000006ccf660' in line]
    result['limits'].append('The initial Vulkan layer query error also occurs in the successful reference and is not the terminal abort.')
    # The successful reference keeps OFF bench events in off-autobench.jsonl.
    for f in old.iterdir():
        if f.is_file() and f.suffix in ('.json','.jsonl','.partial','.log'):
            found = evidence(old, f.name, r'OFF_BENCH.*DONE|"event"\s*:\s*"DONE"')
            if found:
                result['progress']['old_done'].append(dict(file=f.name, matches=found))
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(status=result['status'], current_verified=len(now_files), old_verified=len(old_files),
        changed=sum(not x['equal'] for x in differences), load_bias=hex(base), elf_return=hex(pc),
        reference_run_end=bool(result['progress']['old_run_end']), current_run_end=bool(result['progress']['current_run_end']))))


if __name__ == '__main__':
    main()
