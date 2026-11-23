"""Guard new metadata corpus with the same reviewed ABI/runtime; controlled CRT."""
import argparse,hashlib,json,os,shutil,signal,subprocess,time,re
from pathlib import Path
import cpu_abi,link_guard
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--diagnostics',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--mode',choices=['on','off'],action='append');a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();baseline=a.baseline.resolve();runtime=stage/'runtime-host';runtime.mkdir(exist_ok=True);commands=[]
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for obj in (baseline/'runtime-host').glob('*.o'):shutil.copyfile(obj,runtime/obj.name)
shutil.copyfile(a.diagnostics.resolve()/'lift_dispatch.o',runtime/'lift_dispatch.o')
(stage/'runtime-object-origins.json').write_text(json.dumps({obj.name:{'sha256':h(obj),'baseline_sha256':h(baseline/'runtime-host'/obj.name),'diagnostic_only_replacement':obj.name=='lift_dispatch.o'} for obj in runtime.glob('*.o')},indent=2))
def run(cmd,log,cwd):
 cmd=list(map(str,cmd));commands.append(cmd);r=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);log.write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((r.returncode,log))
 return r.stdout
results=json.loads((stage/'crt-results.json').read_text())['runs'] if (stage/'crt-results.json').exists() else {}
for mode in (a.mode or ['on','off']):
 d=stage/'corpus-evaluation'/mode/'link-ordered';d.mkdir(exist_ok=False);old=baseline/'corpus-evaluation'/mode/'link-ordered'
 objects=sorted((d.parent/'objects').glob('code_*.o'))+[d.parent/'objects/guest_modules_synth.o'];assert len(objects)==466
 cpu_abi.require(objects+[runtime/'guest_context.o',runtime/'guest_context_asm.o'])
 (d/'corpus.rsp').write_text('\n'.join(map(str,objects))+'\n')
 original=json.loads((old/'linked-manifest.json').read_text())['command']
 cmd=[s.replace(str(baseline/'runtime-host'),str(runtime)).replace(str(old/'final.map'),str(d/'final.map')).replace(str(old/'lift-host'),str(d/'lift-host')).replace(str(old/'corpus.rsp'),str(d/'corpus.rsp')) for s in original]
 run(cmd,d/'plan-link.txt',d);shutil.copyfile(d/'final.map',d/'plan.map')
 snap=link_guard.snapshot(d/'plan.map',d/'corpus.rsp',d)
 (d/'policy.json').write_text(json.dumps({'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':snap['members'],'cpu_abi':cpu_abi.ABI_ID.decode()}))
 run(['python3',root/'scripts/link_guard.py','--plan-map',d/'plan.map','--map',d/'final.map','--rsp',d/'corpus.rsp','--policy',d/'policy.json','--manifest',d/'linked-manifest.json','--elf',d/'lift-host','--']+cmd,d/'guarded-link.txt',d)
 env=os.environ.copy();env.update(ME1_ENTRY='0x80',ME1_HLE_LIMIT='2000000',ME1_STOP_AT_PLACEHOLDER='1',ME1_SAMPLE_MS='500',ME1_GUEST_IMAGE=str(a.image.resolve()))
 log=d/'crt.txt';cmd=['qemu-aarch64-static','-cpu','max',str(d/'lift-host')];t=time.monotonic();watchdog=False
 with log.open('wb') as f:
  proc=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
  try:rc=proc.wait(timeout=45)
  except subprocess.TimeoutExpired:
   watchdog=True;proc.send_signal(signal.SIGINT)
   try:rc=proc.wait(timeout=5)
   except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
 text=log.read_text(errors='replace');history=re.findall(r'^HOST_HLE_HISTORY seq=(\d+).*$',text,re.M);names=re.findall(r'^HOST_HLE_CALL (\S+).*$',text,re.M)
 results[mode]={'command':cmd,'env':{k:v for k,v in env.items() if k.startswith('ME1_')},'seconds':time.monotonic()-t,'exit':rc,'watchdog':watchdog,'HLE_logged':len(names),'last_HLE_names':names[-5:],'history_last_seq':int(history[-1]) if history else None,'endpoint':text.splitlines()[-12:],'elf_sha256':h(d/'lift-host'),'log_sha256':h(log),'prior_ffad_stop_absent':'HOST_INDIRECT_UNMAPPED rip=0xffad ' not in text}
 (stage/'crt-results.json').write_text(json.dumps({'commands':commands,'runs':results},indent=2)+'\n');print('CRT_NEW_ENDPOINT',mode,results[mode],flush=True)
