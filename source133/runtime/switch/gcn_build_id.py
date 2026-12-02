from pathlib import Path
import hashlib, sys
root, out = map(Path, sys.argv[1:])
paths = sorted(p for base in ('src', 'include', 'externals/sirit/src', 'externals/sirit/include') for p in (root / base).rglob('*') if p.is_file() and p.suffix in ('.cpp', '.h'))
h = hashlib.sha256(''.join(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths).encode()).hexdigest()
content = f'/* Generated; do not edit. */\n#define GCN_BUILD_ID "{h}"\n'
out.parent.mkdir(parents=True, exist_ok=True)
if not out.exists() or out.read_text() != content:
    out.write_text(content)
