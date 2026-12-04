from pathlib import Path
import subprocess,os,json,shutil,time,signal,uuid
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3359';m=json.loads((R/'out/t2592-thor-01/thor-manifest.json').read_text());run=Path('/data/local/tmp/me1-t1943-'+uuid.uuid4().hex);run.mkdir();shutil.copytree(R/'out/t1966-thor-1g-continuation/seed',run/'savedata')
env=dict(os.environ,ME1_ENTRY='0x80',ME1_GUEST_IMAGE=str(R/'out/wt-yield/out/lift/guest_image.bin'),ME1_NATIVE_THREADS='0',ME1_YIELD_QUOTA='4096',ME1_HLE_LIMIT='0',ME1_STOP_AT_PLACEHOLDER='1',ME1_HEAP_ALLOC='1',ME1_RENDER_STATS='0',ME1_FAST_HLE='1',ME1_FAST_TIER2='1',ME1_COOP_SEMA_PARK='1',ME1_T1943_RUN_ROOT=str(run),ME1_T1948_RET_PC=m['ret_probe']['host_pc'],ME1_T1957_SITES=','.join(x['host_pc']+':'+x['original']+':'+x['guest_pc']for x in m['application_probes']+m['task_probes']),ME1_PAD_SCRIPT='+'.join(f'{3+5*i}-{3+5*i+0.3:g}:0x4000'for i in range(120)))
command=['qemu-aarch64-static','-cpu','max',str(R/'out/t2592-thor-01/thor.elf')];start=time.monotonic();f=(O/'control-game-qemu.log').open('w');p=subprocess.Popen(command,env=env,cwd=run,stdout=f,stderr=subprocess.STDOUT)
(O/'control-qemu-running.json').write_text(json.dumps(dict(pid=p.pid,run=str(run),environment={k:v for k,v in env.items()if k.startswith('ME1_')},command=command)))
found=False
while p.poll() is None and time.monotonic()-start<489:
 time.sleep(2);log=(O/'control-game-qemu.log').read_text(errors='replace')
 if 'sceImeDialogInit' in log or 'IME_DIALOG' in log:found=True;break
if p.poll() is None:p.send_signal(signal.SIGINT)
try:p.wait(timeout=10)
except subprocess.TimeoutExpired:p.kill();p.wait()
f.close();log=(O/'control-game-qemu.log').read_text(errors='replace');x=dict(ime=found,returncode=p.returncode,seconds=time.monotonic()-start,command=command,environment={k:v for k,v in env.items()if k.startswith('ME1_')},run=str(run),status='PASS_IME'if found else 'STOPPED_WITHOUT_IME');(O/'control-game-qemu.json').write_text(json.dumps(x,indent=2));print(x['status'],x['seconds'],flush=True)
