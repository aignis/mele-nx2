from pathlib import Path
import hashlib,json,subprocess,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');O.mkdir(exist_ok=True);(O/'reference').mkdir(exist_ok=True)
U=Path('/home/icasula/e3-t5-f952-20261123/upstream');B=Path('/home/icasula/e1-t1008-object-wakes83/runtime/switch/build-72-all-in-one-ME1/sw_libc_shims.c');assert hashlib.sha256(B.read_bytes()).hexdigest()=='6c600f8771b15f19cf4a46362247fa2bac73a924e9464c112a6b636d0025bd39'
shutil.copy2(B,O/'reference/sw_libc_shims.c')
names=['save_data/savedata.cpp','save_data/savedata.h','save_data/savedata_error.h','save_data/save_instance.cpp','save_data/save_instance.h','save_data/dialog/savedatadialog.cpp','save_data/dialog/savedatadialog_ui.h','save_data/dialog/savedatadialog_ui.cpp','system/commondialog.h']
rows=[]
for n in names:
 p=U/'src/core/libraries'/n;shutil.copy2(p,O/'reference'/p.name);rows.append(dict(path=n,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
for n in ['psf.cpp','psf.h']:shutil.copy2(U/'src/core/file_format'/n,O/'reference'/n)
(O/'provenance.json').write_text(json.dumps(dict(upstream=str(U),revision=subprocess.check_output(['git','-C',str(U),'rev-parse','HEAD'],text=True).strip(),url='https://github.com/shadps4-emu/shadPS4',license='GPL-2.0-or-later',files=rows,base_shims=str(B),base_sha256=hashlib.sha256(B.read_bytes()).hexdigest()),indent=2))
print('Reference copied; E1 files read only')
