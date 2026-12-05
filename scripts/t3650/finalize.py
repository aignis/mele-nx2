"""Seal renderer closure and unchanged cache evidence without executing a link."""
import hashlib, json, subprocess
from pathlib import Path
R = Path('/mnt/v/masseffect/me1-sw2'); O = R/'out/t3650'
W = Path(__file__).resolve().parents[2]
def load(p): return json.loads(Path(p).read_text())
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
manifest = load(O/'configured-inputs.json'); result = load(O/'renderer-result.json')
assert result['status'] == 'PASS_RENDERER_COMPILE_ONLY' and len(result['passed']) == 105 and not result['failed']
assert result['incremental_noop']
before = load(O/'reuse-before.json'); assert len(before) == 103
for row in before:
    assert sha(row['object']) == row['sha256'] and Path(row['object']).stat().st_mtime_ns == row['object_mtime_ns']
    assert sha(row['receipt']) == row['receipt_sha256'] and Path(row['receipt']).stat().st_mtime_ns == row['receipt_mtime_ns']
conditionals = load(O/'conditionals.json'); uses = {}; depfiles = []
for u in manifest['units']:
    if u['name'] not in conditionals['macros']: continue
    rec = load(u['receipt']); assert rec['compile_returncode'] == 0
    # Ninja consumed the original .d into its database. Re-export compiler-only
    # dependencies and require byte equality with the actual compile receipt.
    original = u['command']; flags = []; index = 1
    while index < original.index('-c'):
        value = original[index]
        if value in ['-MMD', '-MP']: index += 1; continue
        if value == '-MF': index += 2; continue
        flags.append(value); index += 1
    target = O/(u['name']+'.d')
    subprocess.run([original[0], *flags, '-MM', '-MP', '-MF', str(target), '-MT', u['object'], original[original.index('-c')+1]], check=True, capture_output=True)
    assert sha(target) == rec['depfile']['sha256'], ('depfile differs from compiled receipt', u['name'])
    depfiles.append(dict(unit=u['name'], path=str(target), sha256=sha(target), identical_to_compile_depfile=True))
    uses[u['name']] = [row['git_path'] for row in rec['headers'] if '/fallback-f952/' in row.get('git_path', '')]
    assert uses[u['name']]
    undefined = subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm', '-u', '-C', u['object']], text=True)
    assert 'tracy' not in undefined.lower()
registry = load(W/'build/noncorpus/providers.json'); assert len(registry['providers']) == 3 and not registry['pending']
for row in registry['providers'].values(): assert sha(row['path']) == row['sha256']
gate = subprocess.run(['ninja', '-C', '/home/icasula/me1-build/t3622-r1', 'control'], capture_output=True, text=True)
assert gate.returncode != 0 and 'source/link contract incomplete' in gate.stdout
(O/'control-gate.log').write_text(gate.stdout+gate.stderr)
assert not list(O.glob('*.nro')) and not list(O.glob('*.elf'))
proof = dict(task='T3650', status='PASS_RENDERER_CLOSURE_ONLY', renderer_units=105, newly_compiled=2, reused_unchanged=103, reused_object_and_receipt_hashes_and_mtimes_identical=True, preprocessor_conditionals=conditionals, fallback_uses=uses, depfiles=depfiles, provider_registry_sha256=sha(W/'build/noncorpus/providers.json'), bound_providers=registry['providers'], link_executed=False, control_complete=False, pending_hito='#164', corpus_regenerated=False)
(O/'closure.json').write_text(json.dumps(proof, indent=2)+'\n')
print('PASS renderer 105/105; only two compiles, 103 unchanged; exact depfiles, Tracy OFF, three providers bound; link blocked')
