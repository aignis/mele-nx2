"""Receipt for the already completed bank, without repeating execution."""
from pathlib import Path
import ast,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3084/qemu');B=Path('/tmp/me1-build/t3084-qemu');run_dir=max(B.glob('run-*'),key=lambda p:p.stat().st_mtime_ns)
s=(W/'scripts/t3084/qemu.py').read_text(encoding='utf-8-sig');node=next(n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='cmd' for t in n.targets));cmd=eval(compile(ast.Expression(node.value),'<cmd>','eval'))
assert 'R0V3 OFF config=absent' in (O/'trigger.log').read_text();assert json.loads((O/'trigger-analysis.json').read_text())['submits']==2
exec(s[s.index('import hashlib\n'):])
