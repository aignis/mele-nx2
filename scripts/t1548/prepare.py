"""T1548 (composicion PARTIAL): read-only input verification and bounded selection."""
from pathlib import Path
import hashlib, json, shutil, subprocess
ROOT = Path('/mnt/v/masseffect/me1-sw2/out')
BASE = ROOT / '127-jumptable-corpus-prepared'
RUNTIME = ROOT / '130-partial-stop'
OUT = ROOT / '130-bounded-dispatch-prepared'
CPU = ROOT / '130-bounded-cpu'
EXPECTED_BASE = '5ce95f6db23c1c0180348f743682a760ce8244b1'
EXPECTED_RUNTIME = '7c9b52fe264d35cfae5b21ac243efbd658336d56'
FROZEN = Path('/home/icasula/e2-t1516-compose127/runtime/switch/build-127-jumptable-corpus-ME1')
def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''): h.update(block)
    return h.hexdigest()
def read(path): return json.loads(path.read_text())
def verify(path, expected):
    actual = sha(path)
    if actual != expected: raise ValueError(f'Hash mismatch: {path}: {actual} != {expected}')
    return actual
def manifest(package):
    count = 0
    for line in (package / 'SHA256SUMS').read_text().splitlines():
        expected, name = line.split(None, 1)
        verify(package / name.lstrip('*'), expected)
        count += 1
    return count
def dump(name, obj): (OUT / name).write_text(json.dumps(obj, indent=2) + '\n')
def main():
    OUT.mkdir(exist_ok=True)
    shutil.copy2(Path(__file__).with_name('RECIPE.txt'), OUT / 'RECIPE.txt')
    b = read(BASE / 'identity-effective.json')
    rt = read(RUNTIME / 'composition-binding.json')
    assert b['composition_commit'] == EXPECTED_BASE
    assert rt['base'] == EXPECTED_BASE and rt['commit'] == EXPECTED_RUNTIME
    assert rt['teardown'] == 'FORBIDDEN' and rt['quiescence'] == 'UNKNOWN'
    assert rt['complete_coverage_certificate'] is False
    assert rt['reference_runtime'] == b['runtime']
    verify(BASE / 'receipt.json', rt['base_receipt_sha256'])
    assert b['NRO']['sha256'] == '9166c51305f067cbab0a0bc5ce5e9741e317fa2e3f3019fda595ac09530025ab'
    checks = {'runtime_manifest': manifest(RUNTIME), 'base_manifest': manifest(BASE)}
    verify(BASE / b['NRO']['name'], b['NRO']['sha256'])
    verify(RUNTIME / 'binary/libpartial-runtime.a', rt['archive_sha256'])
    original = {}
    for name, h in b['runtime'].items():
        path = FROZEN / name
        verify(path, h)
        original[name] = dict(path=str(path), sha256=h)
    for group in ('corpus', 'effective_archives'):
        for path, h in b[group].items(): verify(path, h)
    for path, entry in b['configs'].items(): verify(path, entry['sha256'])
    assert set(rt['replacements']) <= set(original)
    assert not (set(rt['additions']) & set(original))
    assert len(rt['replacements']) == 10 and len(rt['additions']) == 3
    selected = dict(original)
    for group in ('replacements', 'additions'):
        for name, h in rt[group].items():
            path = RUNTIME / 'binary' / name
            verify(path, h)
            selected[name] = dict(path=str(path), sha256=h)
    assert len(selected) == len(original) + 3
    assert len({v['path'] for v in selected.values()}) == len(selected)
    linker = RUNTIME / rt['metadata_linker_script']
    assert linker.is_file()
    def rsp(name, paths): (OUT / name).write_text('\n'.join(paths) + '\n')
    rsp('off-runtime.rsp', (v['path'] for v in original.values()))
    frozen_corpus = (BASE / 'corpus.rsp').read_text().splitlines()
    assert len(frozen_corpus) == len(b['corpus']) and set(frozen_corpus) == set(b['corpus'])
    shutil.copy2(BASE / 'corpus.rsp', OUT / 'off-corpus.rsp')
    rsp('partial-runtime.rsp', (v['path'] for v in selected.values()))
    dump('off-selection.json', dict(runtime=original, corpus=b['corpus'], archives=b['effective_archives'], configs=b['configs'], NRO=b['NRO'], restore='exact frozen 127; no recompilation'))
    dump('partial-runtime-selection.json', selected)
    cpu_recipe = CPU / 'RECIPE.txt'
    dump('preparation.json', dict(task='T1548 (composicion PARTIAL)', candidate_ready=False, link_permitted=False,
        state='PREPARATION_READY_CPU_RECONCILIATION_REQUIRED', base_commit=EXPECTED_BASE,
        runtime_commit=EXPECTED_RUNTIME, base_identity_sha256=sha(BASE/'identity-effective.json'),
        base_link_command_sha256=sha(BASE/'link-command.json'), runtime_binding_sha256=sha(RUNTIME/'composition-binding.json'),
        partial_header=dict(path=str(RUNTIME/'partial-mode.h'),sha256=sha(RUNTIME/'partial-mode.h')),
        metadata_linker_script=dict(path=str(linker),sha256=sha(linker)), checks=checks,
        runtime_original_count=len(original), runtime_selected_count=len(selected),
        runtime_replacements=rt['replacements'], runtime_additions=rt['additions'],
        cpu_recipe=dict(path=str(cpu_recipe),exists=cpu_recipe.exists(),sha256=sha(cpu_recipe) if cpu_recipe.exists() else None),
        cpu_ready=False, soft_flags='MUST_BE_OFF_IN_CPU_INPUT', mode='PARTIAL', teardown='FORBIDDEN', quiescence='UNKNOWN',
        final_gates=['CPU READY and explicit header compatibility', 'reconcile runtime/CPU overlap and immutable owner metadata', 'clean link', 'check_nro and ELF-to-NRO identity', 'single review and parallel ISA'],
        review='PENDING', ISA='PENDING', FTP=False))
    shutil.copy2(Path(__file__), OUT/'prepare.py')
    paths = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != 'SHA256SUMS')
    (OUT/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in paths))
    print(json.dumps(dict(preparation='PASS', checks=checks, runtime_objects=len(selected), corpus_objects=len(b['corpus']), cpu_recipe_exists=cpu_recipe.exists(), link_permitted=False)))
if __name__ == '__main__': main()
