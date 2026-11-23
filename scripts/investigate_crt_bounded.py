"""Controlled CRT expansion of frozen PC corpus; no HLE replacement or promotion."""
import argparse,hashlib,json,os,re,shlex,signal,subprocess,time
from pathlib import Path
import link_guard,cpu_abi
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--image',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();out=a.out.resolve();out.mkdir(exist_ok=False);commands=[]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run(cmd,log,cwd=None):
 cmd=list(map(str,cmd));commands.append(cmd);r=subprocess.run(cmd,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);log.write_bytes(r.stdout)
 if r.returncode:raise RuntimeError((r.returncode,str(log)))
 return r.stdout
old_dispatch=stage/'runtime-host/lift_dispatch.o';new_dispatch=out/'lift_dispatch.o'
line=next(x for x in (stage/'runtime-build-v2.txt').read_text().splitlines() if ' -c ' in x and '/source/lift_dispatch.c' in x)
cmd=shlex.split(line);cmd[cmd.index('-o')+1]=str(new_dispatch);cmd+=['-DME1_HLE_HISTORY','-DLIFT_TRACE_MAX=40000']
run(cmd,out/'compile-dispatch.txt',root/'runtime/host')
(out/'lift_dispatch.c').write_bytes((root/'runtime/switch/source/lift_dispatch.c').read_bytes())
results={}
for mode in ['on','off']:
 d=out/mode;d.mkdir();original=stage/'corpus-evaluation'/mode/'link-ordered'
 (d/'corpus.rsp').write_bytes((original/'corpus.rsp').read_bytes())
 manifest=json.loads((original/'linked-manifest.json').read_text())
 # Derive exact reviewed command and change only diagnostic dispatcher/output paths.
 orig=manifest['command']
 cmd=[x.replace(str(old_dispatch),str(new_dispatch)).replace(str(original/'final.map'),str(d/'final.map')).replace(str(original/'lift-host'),str(d/'lift-host')).replace(str(original/'corpus.rsp'),str(d/'corpus.rsp')) for x in orig]
 run(cmd,d/'plan-link.txt',d);(d/'plan.map').write_bytes((d/'final.map').read_bytes())
 snap=link_guard.snapshot(d/'plan.map',d/'corpus.rsp',d)
 (d/'policy.json').write_text(json.dumps({'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':snap['members'],'cpu_abi':cpu_abi.ABI_ID.decode()}))
 run(['python3',root/'scripts/link_guard.py','--plan-map',d/'plan.map','--map',d/'final.map','--rsp',d/'corpus.rsp','--policy',d/'policy.json','--manifest',d/'linked-manifest.json','--elf',d/'lift-host','--']+cmd,d/'guarded-link.txt',d)
 for limit in [2000,20000,2000000]:
  log=d/('limit'+str(limit)+'.txt');env=os.environ.copy();env.update(ME1_ENTRY='0x80',ME1_HLE_LIMIT=str(limit),ME1_STOP_AT_PLACEHOLDER='1',ME1_SAMPLE_MS='500',ME1_GUEST_IMAGE=str(a.image.resolve()))
  exe=d/'lift-host';command=['qemu-aarch64-static','-cpu','max',str(exe)];commands.append(command);t=time.monotonic();watchdog=False
  with log.open('wb') as f:
   proc=subprocess.Popen(command,env=env,stdout=f,stderr=subprocess.STDOUT)
   try:rc=proc.wait(timeout=45)
   except subprocess.TimeoutExpired:
    watchdog=True;proc.send_signal(signal.SIGINT)
    try:rc=proc.wait(timeout=5)
    except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
  text=log.read_text(errors='replace');hles=re.findall(r'^HOST_HLE_CALL .+$',text,re.M)
  results[mode+'-'+str(limit)]={'exit':rc,'seconds':time.monotonic()-t,'watchdog':watchdog,'env':{k:v for k,v in env.items() if k.startswith('ME1_')},'command':command,'binary_sha256':digest(exe),'last_HLE':hles[-1:] ,'HLE_records':len(hles),'endpoint':text.splitlines()[-4:],'log_sha256':digest(log)}
(out/'results.json').write_text(json.dumps({'scope':'controlled CRT, diagnostic changes only; not promoted','commands':commands,'runs':results},indent=2)+'\n')
print({k:(v['exit'],v['HLE_records'],v['endpoint'][-1:]) for k,v in results.items()})
