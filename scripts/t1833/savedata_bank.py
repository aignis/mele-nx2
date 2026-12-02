from pathlib import Path
import subprocess,json,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
H=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t1833');O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-strlen');rows=[]
for name,cc,flags in [('savedata-qemu','aarch64-linux-gnu-gcc',['-static']),('savedata-asan-ubsan','gcc',['-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
 exe=B/name;cmd=[cc,'-O1','-g',*flags,str(H/'savedata_test.c'),str(H/'savedata-decline.c'),'-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_mutex_unlock','-pthread','-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 p=subprocess.run((['qemu-aarch64-static'] if name.endswith('qemu') else [])+[str(exe)],capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-1000:]);rows.append(dict(name=name,returncode=p.returncode,command=cmd,stdout=p.stdout));print(name,p.stdout.strip(),flush=True)
(O/'savedata-results.json').write_text(json.dumps(rows,indent=2)+'\n')
