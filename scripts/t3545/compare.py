"""Reuse immutable T3536 comparator for F4 versus experimental F1; no results invented."""
import hashlib,subprocess
from pathlib import Path
COMMIT='0f2f5509130e3e5864501759e42ff4ba11e404f2'
W=Path(__file__).resolve().parents[2]
source=subprocess.check_output(['git','-C',str(W),'show',COMMIT+':scripts/t3536/compare.py']).decode()
# Change only candidate identity/path: all units, windows, eligibility and identity checks retained.
assert "'T3490':R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro'" in source
source=source.replace('T3490','T3540').replace('t3490/T3540-BLACKBOX-AUTO-ME1.nro','t3540/T3540-F1-EXPERIMENTAL-ME1.nro')
exec(compile(source,'T3536 conserved comparator adapted to F1','exec'),dict(__file__=str(__file__),__name__='__main__'))
