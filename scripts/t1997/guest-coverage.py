"""Read-only guest symbol-name coverage against F0."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t1995'))
from elf import read
R=Path('/mnt/v/masseffect/me1-sw2/out')
def names(p):
 b,s,y,ph=read(p)
 return {k for k in y if k.startswith('_fn_0x')}
a=names(R/'t1992-f1a/F1a-quota-no-profiler-ME1-nx2.elf');b=names(R/'t1980-f0/F0-base133-ME1-nx2.elf');assert a==b and len(a)==75320
(R/'t1992-f1a/isa-evidence-t1995/guest-symbol-coverage.json').write_text(json.dumps(dict(status='PASS',baseline='F0',guest_symbols=75320,exact_guest_symbol_name_set=True),indent=2));print('Guest symbol coverage PASS',len(a))
