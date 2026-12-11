from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3049/qemu-final';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3049-qemu');B.mkdir(parents=True,exist_ok=True)
prefix=Path('/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu');inc=prefix/'include/c++/13'
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O2','-pthread','-DR0V3_TEST','-nostdinc++','-isystem',str(inc),'-isystem',str(inc/'aarch64-linux-gnu'),'-isystem',str(inc/'backward'),'-I'+str(W/'renderer/base133/layers/01')]
objs=[]
for src in ['scripts/t3039/fixture.cpp','runtime/switch/source/t2736/capture.cpp','runtime/switch/source/t2736/profile.cpp','runtime/switch/source/t2736/cpu_sample.cpp']:
 obj=B/(Path(src).stem+'.o');p=subprocess.run(cmd+['-c',str(W/src),'-o',str(obj)],capture_output=True,text=True);(O/(obj.name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr;objs.append(str(obj))
link=['aarch64-linux-gnu-gcc','-pthread',*objs,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(O/'fixture.elf')];subprocess.run(link,check=True)
rows=[]
for mode in ['known','blocking','failure','regression','crossframe','overflow','off']:
 path=O/mode;command=['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(O/'fixture.elf'),str(path),mode,'0','3039'];p=subprocess.run(command,capture_output=True,text=True,timeout=60);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stderr);row=json.loads(p.stdout);rows.append(dict(mode=mode,result=row));print('PASS QEMU',mode,flush=True)
 if mode!='off':
  cpu=json.loads(Path(str(path)+'.cpu.json').read_text());total=json.loads(Path(str(path)+'.profile.json').read_text());assert total['metadata']['completed_frame_marks']==3
  if mode=='known':assert sum(x['valid'] for x in cpu['opcodes'])==6000
  if mode=='blocking':assert row['work_wall_ns']-row['thread_cpu_ns']>60000000
  if mode=='failure':assert cpu['read_failures']>0
  if mode=='regression':assert sum(x['failed'] for x in cpu['opcodes'])==6000
  if mode=='crossframe':assert sum(x['cross_frame'] for x in cpu['opcodes'])==1
  if mode=='overflow':assert cpu['dropped_observation_records']==18000-4096
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',scope='AArch64 Linux fixture; not Horizon SVC permissions or GPU/present',rows=rows,compile=cmd,link=link,sha256=hashlib.sha256((O/'fixture.elf').read_bytes()).hexdigest()),indent=2))


