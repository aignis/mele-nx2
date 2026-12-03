"""Directed regression: default OFF is accepted only with complete startup and operator evidence."""
import runpy
from pathlib import Path
m=runpy.run_path(str(Path(__file__).with_name('audit.py')));gate=m['gate'];startup=m['startup_check']
prefix='RUN_BEGIN build=b run=r';begin=prefix+'\n';journal='115 journal kind=boot record=1 ms=1\n115 journal kind=periodic record=2 ms=2\n'
assert startup(begin,begin,journal,{1:{},2:{}},prefix)
assert not startup('',begin,journal,{1:{},2:{}},prefix)
assert not startup(begin,begin,journal,{2:{}},prefix)
assert not startup(begin,begin,journal.splitlines(True)[1],{1:{}},prefix)
assert not startup(begin,begin,journal.replace('record=2','record=3'),{1:{}},prefix)
assert gate(True,True,True,True,True,False) # no explicit disabled required
for i in range(5):
 args=[True]*5+[False];args[i]=False;assert not gate(*args)
assert not gate(True,True,True,True,True,True) # any enabled rejects OFF
print('PASS default OFF + all evidence; reject truncated startup, missing boot/seq, journal gap, activation or missing operator/identity/source evidence')
