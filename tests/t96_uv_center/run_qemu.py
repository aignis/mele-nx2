import subprocess,os,time,json,hashlib,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(exist_ok=True);src=Path(__file__).resolve().parent
elf=Path('/home/icasula/e2-09-qemu-gate-20261124/mock-build/lift-host')
assert hashlib.file_digest(elf.open('rb'),'sha256').hexdigest()=='e06d844d2a2e4e307fe7263889fc1f5176f19431b85140f2f98aaa6e95ed6800', 'Native breakpoint ELF mismatch'
lock=Path('/home/icasula/qemu-bank.lock');d=json.loads(lock.read_text());assert d['owner']=='E3 T96';d['pid']=os.getpid();lock.write_text(json.dumps(d))
cmd=['taskset','-c','0,1','qemu-aarch64-static','-cpu','max','-g','54996']
for k,v in dict(ME1_ENTRY='0x80',ME1_YIELD_QUOTA='4096',ME1_HLE_LIMIT='0',ME1_STOP_AT_PLACEHOLDER='0',ME1_HEAP_ALLOC='1',ME1_RENDER_STATS='0',ME1_SAMPLE_MS='1000',ME1_CROSS_PERIODIC='1',ME1_FAST_HLE='1',ME1_FAST_TIER2='0',ME1_GUEST_IMAGE='/home/icasula/e2-09-qemu-gate-20261124/guest_image.bin').items():cmd+=['-E',k+'='+v]
cmd+=[str(elf)]
(out/'command.json').write_text(json.dumps(dict(command=cmd,binary_sha256=hashlib.file_digest(elf.open('rb'),'sha256').hexdigest()),indent=2))
with (out/'qemu.log').open('w') as qlog,(out/'gdb.log').open('w') as glog:
 q=subprocess.Popen(cmd,stdout=qlog,stderr=qlog,cwd=out);time.sleep(1)
 g=subprocess.Popen(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gdb','-q','-batch',str(elf),'-x',str(src/'observe-native.gdb')],stdout=glog,stderr=glog,cwd=out)
 try:g.wait(timeout=600)
 except subprocess.TimeoutExpired:g.kill();g.wait()
 finally:
  if q.poll() is None:q.kill()
  q.wait()
(out/'process.json').write_text(json.dumps(dict(qemu_return=q.returncode,gdb_return=g.returncode),indent=2))
print('QEMU/GDB finished',flush=True)
