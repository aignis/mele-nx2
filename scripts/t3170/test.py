from pathlib import Path
import subprocess,json,time,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3170');B=Path('/tmp/me1-build/t3170-bank');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True);results={}
for mode,cc in [('native','gcc'),('qemu','aarch64-linux-gnu-gcc')]:
 binary=B/mode;cmd=[cc,'-std=gnu11','-pthread','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function','-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3170/fixture.c'),str(W/'runtime/switch/source/lift_calibration.c'),str(W/'runtime/switch/source/lift_scene_observe.c'),'-lm','-o',str(binary)]
 if mode=='native':cmd[1:1]=['-fsanitize=address,undefined','-g']
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 d=O/(mode+'-'+str(time.time_ns()));d.mkdir();run=[str(binary),str(d)]if mode=='native'else ['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(binary),str(d)];p=subprocess.run(run,capture_output=True,text=True);(O/(mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
 rows=[json.loads((d/('scene-'+phase+'.json')).read_text())for phase in ['menu','loading','mark']];assert [r['observation']['valid']for r in rows]==[0,0,1];assert rows[2]['capture_id']==99 and rows[2]['mark_id']==1;assert len(list(d.glob('scene-mark*')))==1;assert rows[2]['observation']['loaded_world_package']=='BIOA_PRO00';assert rows[2]['observation']['reciprocal'];results[mode]=dict(directory=str(d),binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),compile=cmd,run=run)
(O/'result.json').write_text(json.dumps(dict(status='PASS',scope='Synthetic reflection/guest memory; actual bounded readers and observer. No loaded game or physical readiness claim.',tests=results),indent=2));print('PASS ASan/UBSan and QEMU: one mark, three phases, zero read/ticket overlap, rejection causes retained')
