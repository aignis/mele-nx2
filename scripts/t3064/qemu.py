from pathlib import Path
import subprocess,hashlib,json,os
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3064/qemu';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3064-qemu');B.mkdir(parents=True,exist_ok=True)
inc=Path('/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13');lib='/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a';commit='776ba09263e87fe9b2020fac65304f424b6f0b2b';G=['git','--git-dir='+str(R/'.git')]
inputs={}
for p in ['scripts/t3059/fixture.cpp','renderer/base133/layers/01/t3059_present.h','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/t2736_hooks.h','renderer/base133/layers/01/lift_videocore_abi.h']:
 raw=(W/p).read_bytes().replace(b'\r\n',b'\n');blob=subprocess.check_output(G+['show',commit+':'+p]);assert raw==blob;target=B/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(blob);inputs[p]=hashlib.sha256(blob).hexdigest()
cmd=['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-O2','-pthread','-nostdinc++','-isystem',str(inc),'-isystem',str(inc/'aarch64-linux-gnu'),'-isystem',str(inc/'backward'),'-I'+str(B/'renderer/base133/layers/01'),'-c',str(B/'scripts/t3059/fixture.cpp'),'-o',str(B/'fixture.o')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
link=['aarch64-linux-gnu-gcc','-pthread',str(B/'fixture.o'),lib,'-lm','-o',str(O/'fixture.elf')];subprocess.run(link,check=True)
run=['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu',str(O/'fixture.elf'),str(O/'present-waits.jsonl')];p=subprocess.run(run,capture_output=True,text=True,env=dict(os.environ,GFX_DIAG='0'),timeout=30);(O/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
header,*frames,summary=[json.loads(s) for s in (O/'present-waits.jsonl').read_text().splitlines()];assert not header['gfx_diag_required'] and len(frames)==4
for i,f in enumerate(frames):
 assert f['frame']==i+1 and f['tickets'][0]['ticket']==i+1
 assert f['ticket_wait_ns']==sum(t['wait_ns'] for t in f['tickets'])
 assert f['present_ns']==f['ticket_wait_ns']+f['wait_gpu_idle_ns']+f['other_ns']
assert frames[1]['ticket_wait_ns']>=25000000 and frames[1]['wait_gpu_idle_ns']<10000000
assert frames[2]['wait_gpu_idle_ns']>=25000000 and frames[2]['ticket_wait_ns']<10000000
assert frames[3]['result']==-5 and frames[3]['stage']==2 and frames[3]['wait_gpu_idle_ns']==0
assert summary['frames']==4 and summary['dropped']==0 and summary['retained']==4
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',commit=commit,inputs=inputs,compile=cmd,link=link,command=run,frames=frames,summary=summary,binary_sha256=hashlib.sha256((O/'fixture.elf').read_bytes()).hexdigest(),scope='Actual production queue and timing header on AArch64 Linux with fake GPU waits; no Horizon or physical GPU/present claim; GFX_DIAG=0'),indent=2));print('PASS QEMU ticket/GPU delays, ownership/failure, four per-frame totals; GFX_DIAG=0')
