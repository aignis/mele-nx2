from pathlib import Path
import subprocess,shutil,json,hashlib
H=Path(__file__).parent;O=Path('/mnt/v/masseffect/me1-sw2/out/126-savedata-fix');B=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');R=O/'reference';R.mkdir(exist_ok=True)
for n in ['savedata.cpp','savedata.h','savedata_error.h','save_instance.cpp','save_instance.h'] : shutil.copy2(B/'reference'/n,R/n)
shutil.copy2(B/'provenance.json',R/'shadps4-provenance.json')
for n in ['RECIPE.txt','finalize.py']:
 source=H/n;dest=O/n if n=='RECIPE.txt' else O/'source'/n
 if source.resolve()!=dest.resolve():shutil.copy2(source,dest)
image=Path('/home/icasula/e2-t29-qemu-20261124/guest_image.bin')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
segments=[(0x161f444,0x161f57c),(0x1c59ed2,0x1c59fd0),(0x16429a0,0x16429c7),(0x1642dd9,0x1642df0)]
parts=[]
for start,end in segments:
 parts.append(subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--start-address='+hex(start),'--stop-address='+hex(end),str(image)],text=True))
(O/'guest-arguments.dis').write_text('\n'.join(parts))
(O/'argument-evidence.json').write_text(json.dumps({'guest_image':str(image),'sha256':sha(image),'search_161f57a':{'key':3,'order':1,'capacity':1024,'params':True,'infos':True,'dirname':'r14, runtime string unavailable'},'search_1c59fcf':{'key':0,'order':0,'capacity':1024,'params':False,'infos':True},'setparam_16429c7':{'type':0,'size':1328},'saveicon_1642df0':{'structure_guest':hex(0x277f178),'payload':'runtime value unavailable'},'scope':'static callers observed in both 125 logs; relocated addresses and synthetic payloads in regression; no captured structure snapshots'},indent=2))
# Confirm provider references and PIE-only replacement; effective shim identity retained.
bind=json.loads((O/'binding.json').read_text());assert bind['interface_unchanged']
for obj in (O/'objects').glob('*.o'):
 out=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h',str(obj)],text=True);assert 'AArch64' in out and 'REL (Relocatable file)' in out
(O/'verification.json').write_text(json.dumps({'task':'T1489 (correccion de guardado)','result':'PASS','baseline':'DirNameSearch 0x809f0000 and SetParam/SaveIcon 0x809f0007 reproduced with no-overwrite rename','sanitizers':'ASan + UBSan, POSIX and compiled __SWITCH__ backend on host','data':'synthetic profile, PSF and icon distinct; persisted artifacts in fixtures-posix and fixtures-switch','switch':'three AArch64 -fPIE objects, no LTO; no NRO link or console test','limits':'No physical SD/power-loss validation; rollback backup is recoverable on next access, not an atomic Horizon replacement; FIOS untouched; single title; block quota not enforced'},indent=2))
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.relative_to(O).as_posix()+'\n' for p in files))
print('FINAL PASS',len(files),'hashes; shim preserved; source-level arguments retained')
