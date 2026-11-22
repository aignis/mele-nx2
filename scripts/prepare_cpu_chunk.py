"""Apply the existing, liveness-checked FlagM2 lowering to a re-emitted chunk."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from rewrite_flagm2 import rewrite

source, target = map(Path, sys.argv[1:])
stats, problems, entry = Counter(), [], {}
text = rewrite(source.read_text(), source.name, stats, problems, entry)
if problems:
    raise SystemExit('unsafe FlagM2 rewrite: ' + repr(problems))
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(text.encode())
(target.parent/'lowering.json').write_text(json.dumps(dict(stats), indent=2))
print(f'CPU_A78C_LOWERING_PASS sites={sum(stats.values())} live=0 output={target}')
