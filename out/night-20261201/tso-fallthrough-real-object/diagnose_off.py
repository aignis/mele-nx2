from pathlib import Path
D=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-object');ns={};exec((D.parent/'tso-fallthrough-real-site/analyze.py').read_text().split('src=Path(')[0],ns);ELF=ns['ELF'];old=ELF('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_125.o');off=ELF('/tmp/me1-build/t1885/off.o')
a={s['name']:s for s in old.symbols};b={s['name']:s for s in off.symbols}
print('only original',[(k,v) for k,v in a.items() if k not in b][:15]);print('only off',[(k,v) for k,v in b.items() if k not in a][:15]);print('strtab orig',old.data(old.names.index('.strtab'))[:130]);print('strtab off',off.data(off.names.index('.strtab'))[:130]);print('sizes',len(old.b),len(off.b));print('original header',old.b[:64].hex());print('off header',off.b[:64].hex())
import shutil
for c in ['clang','clang-18','llvm-mc','llvm-objdump']:print(c,shutil.which(c))
