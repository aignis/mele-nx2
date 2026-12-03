"""Verify shipped flip menu and prepare the existing viewport fix; no compilation."""
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
out = root / 'out/t2670'
out.mkdir(exist_ok=True)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args): return subprocess.check_output(['git', *args]).decode()
source = root / 'out/t2656/source/runtime/switch/source/lift_overlay.c'
text = source.read_text()
receipt = json.loads((root / 'out/t2656/lift_overlay.o.receipt.json').read_text())
identity = json.loads((root / 'out/t2656/identity.json').read_text())
obj = root / 'out/t2656/objects/lift_overlay.o'
assert sha(obj) == identity['selected']['switch']['/mnt/v/masseffect/me1-sw2/out/t2656/objects/lift_overlay.o']
assert sha(source) == receipt['sources'][0]['git_blob_sha256']
nro = root / 'out/t2656/F4-22-flip-trace-ME1.nro'
assert sha(nro) == 'fab53a0b27cd66377e5b4bf77c31e2bc074d96fdcc6d63aa5fb297e6d5b11100'
assert '-DLIFT_FLIP_DIAGNOSTIC=1' in receipt['command']
assert 'overlay_menu_rows' not in text
assert 's->selected=(s->selected+count-1)%count' in text
assert 's->submenu=1;s->selected=0' in text
assert 's->selected==11)lift_trace_capture_action()' in text
approved = git('show', 'efc70df1:runtime/switch/source/lift_overlay.c')
start = approved.index('/* Keep the selectable range')
end = approved.index('void lift_overlay_init', start)
helper = approved[start:end].replace('(LIFT_RUNTIME_TRACE?12u:11u)', '(11u+T2624_TRACE)')
fixed = text.replace('void lift_overlay_init', helper + 'void lift_overlay_init', 1)
fixed = fixed.replace('s->submenu?(11+T2624_TRACE):6', 'overlay_menu_count(s->submenu)')
start = fixed.index('  size_t used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\\n%s",sub?')
end = fixed.index('  if(__atomic_load_n(&g_config_save_error', start)
fixed = fixed[:start] + '  overlay_menu_rows(dst,n,rows,sub,sel);\n  size_t used;\n' + fixed[end:]
(out / 'viewport.diff').write_text(''.join(difflib.unified_diff(text.splitlines(True), fixed.splitlines(True),
    fromfile='a/runtime/switch/source/lift_overlay.c', tofile='b/runtime/switch/source/lift_overlay.c')))
cmd = ['wsl', '-d', 'Ubuntu', '--', '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump',
       '-dr', '--disassemble=lift_overlay_input', '/mnt/v/masseffect/me1-sw2/out/t2656/objects/lift_overlay.o']
asm = subprocess.check_output(cmd).decode()
assert 'R_AARCH64_CALL26\tlift_trace_capture_action' in asm
(out / 'input.asm').write_text(asm)
result = dict(candidate=sha(nro), overlay_object=sha(obj), overlay_source=sha(source),
    source_commit=receipt['sources'][0]['commit'], approved_fix='efc70df1 / integrated 06ddc930',
    missing='bounded six-row single-line viewport; trace action itself present',
    controller='Hold ZL+ZR+Minus >=1s, release; enter Avanzado with A; release; '
               'Up once (0 -> 11); release; A once. Each navigation needs a fresh press.',
    status='B twice closes menu; existing HUD appends capture status when closed.',
    minimal_fix='Restore approved helper and rendering call, using 11+T2624_TRACE '
                'instead of LIFT_RUNTIME_TRACE to preserve private recorder row.',
    limits='Static source/receipt/object validation; no compilation or new physical run. '
           'Existing QEMU capture harness does not prove menu visibility.')
(out / 'evidence.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
