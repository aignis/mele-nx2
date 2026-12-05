"""Check real preprocessor conditionals and prove only two compilations are scheduled."""
import hashlib, json, re, subprocess
from pathlib import Path
R = Path('/mnt/v/masseffect/me1-sw2'); O = R/'out/t3650'
B = Path('/home/icasula/me1-build/t3622-r1')
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
manifest = json.loads((O/'configured-inputs.json').read_text())
units = [u for u in manifest['units'] if u['source'].startswith('renderer/')]
pending = ['src__video_core__buffer_cache__buffer_cache.cpp.o', 'src__video_core__amdgpu__liverpool.cpp.o']
assert len(units) == 105 and sum(u['reused_source_equivalent'] for u in units) == 103
dry = subprocess.check_output(['ninja', '-n', '-C', str(B), *[u['object'] for u in units]], text=True)
assert dry.count('COMPILE ') == 2, dry
(O/'scheduled.txt').write_text(dry)
before = []; macros = {}
for u in units:
    if u['name'] not in pending:
        obj, receipt = Path(u['object']), Path(u['receipt'])
        before.append(dict(name=u['name'], object=str(obj), sha256=sha(obj), object_mtime_ns=obj.stat().st_mtime_ns, receipt=str(receipt), receipt_sha256=sha(receipt), receipt_mtime_ns=receipt.stat().st_mtime_ns))
        continue
    cmd = u['command']; flags = []; at = 1
    while at < cmd.index('-c'):
        token = cmd[at]
        if token in ['-MMD', '-MP']: at += 1; continue
        if token == '-MF': at += 2; continue
        flags.append(token); at += 1
    output = subprocess.check_output([cmd[0], *flags, '-dM', '-E', cmd[cmd.index('-c')+1]], text=True)
    (O/(u['name']+'.macros.txt')).write_text(output)
    definitions = {}
    for line in output.splitlines():
        match = re.match(r'#define (\w+)\s*(.*)', line)
        if match: definitions[match[1]] = match[2]
    assert 'TRACY_ENABLE' not in definitions, 'do not turn on Tracy through a defined-zero macro'
    assert definitions['__SWITCH__'] == definitions['__SWITCH2__'] == '1'
    assert definitions['T3367_BLACKBOX_GUARD'] == definitions['T577_ENABLE'] == '1'
    include_flags = [f for f in cmd if f.startswith('-I')]
    assert include_flags[-1].endswith('/renderer/base133/fallback-f952')
    macros[u['name']] = {name:definitions.get(name) for name in ['TRACY_ENABLE', 'TRACY_GPU_ENABLED', '__unix__', 'PTHREAD_ADAPTIVE_MUTEX_INITIALIZER_NP', '__SWITCH__', '__SWITCH2__', 'T3367_BLACKBOX_GUARD', 'T577_ENABLE']}
(O/'reuse-before.json').write_text(json.dumps(before, indent=2)+'\n')
(O/'conditionals.json').write_text(json.dumps(dict(source_commit=manifest['source_commit'], macros=macros, scheduled_compilations=2, reused_units=103, defines_changed=False, fallback_last=True), indent=2)+'\n')
print('PASS: only two compiles; Tracy disabled by original undefined TRACY_ENABLE; selected defines preserved')
