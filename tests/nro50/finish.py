from pathlib import Path
import subprocess,time,shutil,json,hashlib
r=Path(__file__).resolve().parents[2]
log=Path('/home/icasula/e2-nro50-library.log')
while 'FULL_LIBRARY_PASS' not in log.read_text():
 if 'Traceback' in log.read_text():raise SystemExit('library failed')
 time.sleep(10)
for name in ['seal_library.py','build.py','validate.py']:
 with Path('/home/icasula/e2-nro50-'+name+'.log').open('w') as f:
  subprocess.run(['python3',str(r/'tests/nro50'/name)],cwd=r,stdout=f,stderr=subprocess.STDOUT,check=True)
elf=r/'runtime/switch/build-50-phase3-ME1/50-phase3-ME1-nx2.elf'
with Path('/home/icasula/e2-nro50-isa.log').open('w') as f:subprocess.run(['python3',str(r/'scripts/e2_audit_09_isa.py'),str(elf),str(r/'out/nro50-isa.json')],stdout=f,stderr=subprocess.STDOUT,check=True)
src=r/'dist/50-phase3-ME1.nro';dst=Path('/home/icasula/nro-staging-20261127')/src.name;shutil.copy2(src,dst)
meta=dict(path=str(dst),bytes=dst.stat().st_size,sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),build_id=dst.read_bytes()[0x40:0x50].hex(),elf=str(elf),elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),library=str(r/'out/nro50-library/libshadps4_videocore_sw2.a'),source_commit=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip(),qemu='PENDING missing historical QEMU B1 corpus',FTP=False)
(r/'out/nro50-delivery.json').write_text(json.dumps(meta,indent=2));print(json.dumps(meta),flush=True)
