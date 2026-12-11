"""Run the retained Horizon NRO probe bank, never a Linux simulation substitute."""
import argparse, datetime, hashlib, json, os, pathlib, subprocess
p=argparse.ArgumentParser();p.add_argument('--hosrun',default='/tmp/me1-hos-build/src/hosrun');a=p.parse_args()
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2130-qemu';O.mkdir(exist_ok=True)
M=W/'metadata/tasks/T2130';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
base=json.loads((W/'metadata/tasks/T2128/receipt.json').read_text())
nro=R/'out/t2128-sparse/sparse-probe.nro';elf=nro.with_suffix('.elf')
for f in [nro,elf]:assert sha(f)==base['artifacts'][f.name]['sha256']
sd=O/'sdmc';sd.mkdir(exist_ok=True)
cmd=['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',a.hosrun,'--sdmc',str(sd),str(nro)]
env=os.environ.copy();env['HOS_LOG_LEVEL']='info'
r=subprocess.run(cmd,env=env,capture_output=True,timeout=55)
log=O/'qemu.log';log.write_bytes(r.stdout+r.stderr)
runner=pathlib.Path(a.hosrun)
receipt=dict(task='T2130',candidate_commit='91123cc3343c319a64375f309a7e73de57d1fe6b',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command=cmd,environment={'HOS_LOG_LEVEL':'info'},returncode=r.returncode,output=log.read_text(errors='replace'),output_path=str(log.relative_to(R)),output_sha256=sha(log),qemu_version=subprocess.check_output(['qemu-aarch64-static','--version'],text=True).splitlines()[0],qemu_sha256=sha('/usr/bin/qemu-aarch64-static'),runner={'path':str(runner),'exists':runner.exists(),'sha256':sha(runner) if runner.is_file() else None},artifacts={f.name:{'path':str(f.relative_to(R)),'sha256':sha(f),'bytes':f.stat().st_size} for f in [nro,elf]},bank_recipe={'path':'tests/sirit_determinism/run-switch.sh','sha256':sha(W/'tests/sirit_determinism/run-switch.sh')},status='BLOCKED_MISSING_HOSRUN' if not runner.is_file() else 'EXECUTED_REQUIRES_OUTPUT_REVIEW',qemu_gate='PENDING_NOT_PASS',candidate_executed=False if not runner.is_file() else None,limits=['No candidate instruction executed when hosrun is absent. QEMU installed/version is not a candidate gate.','Original bank loads Switch ABI NRO through locally adapted hosrun; not native Horizon execution.','No shader-bank coverage reusable as sparse/Vulkan service coverage.','No 14 host simulation cases repeated. No source/object/link/NRO changes. No FTP.','Any future successful loader run needs explicit evidence of probe completion; loader exit zero alone does not establish sparse support or physical GPU behavior.'])
for f in [O/'receipt.json',M/'receipt.json']:f.write_text(json.dumps(receipt,indent=2)+'\n')
(M/'qemu.log').write_bytes(log.read_bytes())
print(json.dumps({'status':receipt['status'],'returncode':r.returncode,'output':receipt['output'],'nro_sha256':sha(nro)}))
