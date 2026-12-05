from pathlib import Path
import subprocess,json,hashlib
H=Path(__file__).resolve().parent;O=Path('/mnt/v/masseffect/me1-sw2/out/t1936-thor-savedata');B=Path('/tmp/me1-build/t1936')
rows=[]
for target,cc,cpp in [('host','gcc','g++'),('aarch64-linux','aarch64-linux-gnu-gcc','/home/icasula/e2-t238-toolchain/usr/bin/aarch64-linux-gnu-g++-13')]:
 obj=B/(target+'-contract.o');exe=B/(target+'-contract')
 extra=['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/lib/','-B/usr/aarch64-linux-gnu/bin/','-L/home/icasula/e2-t238-toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13','-static'] if target!='host' else []
 cmds=[[cc,'-O2','-pthread','-c',str(H/'contract.c'),'-o',str(obj)],[cpp,*extra,'-pthread',str(obj),str(O/target/'libthor_savedata.a'),'-Wl,--wrap=pthread_mutex_lock,--wrap=pthread_mutex_unlock','-o',str(exe)],(['qemu-aarch64-static'] if target!='host' else [])+[str(exe)]]
 for i,cmd in enumerate(cmds):
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=60);(O/(target+'-contract-'+str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;rows.append(dict(command=cmd,returncode=p.returncode,stdout=p.stdout))
(O/'contract-receipt.json').write_text(json.dumps(rows,indent=2)+'\n');print('PASS real mutex contracts host and QEMU')
