"""Repeat accredited directed QEMU bank in independent T2409 output."""
from pathlib import Path
import shutil,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');old=R/'out/t2382-t2388-fp-candidate/bank';O=R/'out/t2409-fp/qemu';O.mkdir(exist_ok=True)
shutil.copyfile(old/'cases.json',O/'cases.json')
for n in ['bank.py','fault.py']:
 source=old/n;text=source.read_text().replace('out/t2382-t2388-fp-candidate/bank','out/t2409-fp/qemu').replace('/tmp/me1-build/t2388-bank','/tmp/me1-build/t2409-qemu')
 (O/n).write_text(text);exec(compile(text,str(O/n),'exec'),dict(__file__=str(O/n)))
