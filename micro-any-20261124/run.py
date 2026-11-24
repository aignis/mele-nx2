from pathlib import Path
import subprocess,os,json,time
p=Path(__file__).resolve().parent;b=p.parent/'bankfix-20261124-0556';v=p.parent/'ablation-20261124-0530/validator/usr/bin/spirv-val'
env=dict(os.environ,MESA_SHADER_CACHE_DISABLE='true',LP_NUM_THREADS='1',LP_NATIVE_VECTOR_WIDTH='256',VK_LAYER_PATH=str(b/'validation-layer/usr/share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(b/'validation-layer/usr/lib/x86_64-linux-gnu'),VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation')
rows=[]
for kind in ['workgroup','wave']:
 for sentinel in ['0x5a5a5a5a','0']:
  d=p/('final-'+kind+'-sentinel-'+sentinel);d.mkdir()
  gen=[str(p/'generate'),kind,sentinel];r=subprocess.run(gen,cwd=d,capture_output=True,text=True,timeout=20);(d/'generate.log').write_text(r.stdout+r.stderr);assert r.returncode==0
  cmd=[str(v),'--target-env','vulkan1.3',str(d/'micro.spv')];r=subprocess.run(cmd,capture_output=True,text=True);(d/'spirv-val.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
  subprocess.run([str(v.parent/'spirv-dis'),str(d/'micro.spv'),'-o',str(d/'micro.spvasm')],check=True)
  cmd=[str(p/'run_gpu'),str(d/'micro.spv')];t=time.monotonic();r=subprocess.run(cmd,cwd=d,env=env,capture_output=True,text=True,timeout=55);(d/'stdout.log').write_text(r.stdout);(d/'stderr.log').write_text(r.stderr);assert r.returncode==0
  assert 'VUID-' not in r.stdout+r.stderr and 'Validation Error' not in r.stdout+r.stderr
  rows.append(dict(kind=kind,sentinel=sentinel,command=cmd,generator=gen,environment={k:env[k] for k in ['MESA_SHADER_CACHE_DISABLE','LP_NUM_THREADS','LP_NATIVE_VECTOR_WIDTH','VK_LAYER_PATH','LD_LIBRARY_PATH','VK_INSTANCE_LAYERS']},seconds=time.monotonic()-t,spirv_val=0,vulkan_errors=0,cases=195));(p/'runs.json').write_text(json.dumps(rows,indent=2));print(kind,sentinel,round(rows[-1]['seconds'],2),flush=True)
