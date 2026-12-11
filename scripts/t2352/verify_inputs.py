"""Recheck frozen control and all selected F4 link inputs (Windows or WSL)."""
import sys
from compose import read, check
m=read(sys.argv[1])
for group in ('frozen','selected'):
    for inputs in m[group].values():
        for p,h in inputs.items():check(p,h)
print('PASS frozen and selected inputs')
