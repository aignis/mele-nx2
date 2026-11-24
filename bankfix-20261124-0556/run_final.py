from pathlib import Path
import subprocess,os,signal,time,json,hashlib,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=Path(__file__).resolve().parent
results=[]
for repeat in ['A','B']:
 for stop in [9,10,11]:
  d=p/f'normal-v3-{repeat}-stop{stop}';d.mkdir(exist_ok=False)
  env=dict(os.environ,MESA_SHADER_CACHE_DISABLE='true',LP_NUM_THREADS='1',LP_NATIVE_VECTOR_WIDTH='256',VK_LAYER_PATH=str(p/'validation-layer/usr/share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(p/'validation-layer/usr/lib/x86_64-linux-gnu'),VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation');env.pop('E3_OMIT_GUEST_BYTE',None)
  c=[str(p/'bank-control-v3'),'/home/icasula/e3-t5-f952-20261123/capture/generic-flip_001.me1cap','-1',str(stop)]
  t=time.monotonic();proc=subprocess.Popen(c,cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);timeout=False
  try:o,e=proc.communicate(timeout=55)
  except subprocess.TimeoutExpired:
   timeout=True;os.killpg(proc.pid,signal.SIGTERM)
   try:o,e=proc.communicate(timeout=4)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);o,e=proc.communicate()
  (d/'stdout.log').write_bytes(o);(d/'stderr.log').write_bytes(e)
  messages=[l for l in (o+e).decode(errors='replace').splitlines() if 'VUID-' in l or 'Validation Error' in l];row={'validation_messages':messages,'repeat':repeat,'stop':stop,'exit_code':proc.returncode,'timeout':timeout,'seconds':time.monotonic()-t,'command':c,'environment':{k:env[k] for k in ['MESA_SHADER_CACHE_DISABLE','LP_NUM_THREADS','LP_NATIVE_VECTOR_WIDTH']},'files':[{'name':q.name,'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()} for q in d.glob('*.bin')]};results.append(row);(p/'normal-v3-results.json').write_text(json.dumps(results,indent=2));print(repeat,stop,proc.returncode,round(row['seconds'],2),'files',len(row['files']),flush=True)
  if proc.returncode or messages:
   print((o+e).decode(errors='replace')[-3500:],flush=True);raise SystemExit(1)
