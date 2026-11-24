from pathlib import Path
import subprocess,os,signal,time,json,hashlib
p=Path(__file__).resolve().parent;b=p.parent/'bankfix-20261124-0556';rows=[]
for target,stop in [(9,9),(9,10),(9,11),(10,10),(10,11)]:
 d=p/f'repeat-target{target}-stop{stop}';d.mkdir()
 env=dict(os.environ,MESA_SHADER_CACHE_DISABLE='true',LP_NUM_THREADS='1',LP_NATIVE_VECTOR_WIDTH='256',VK_LAYER_PATH=str(b/'validation-layer/usr/share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(b/'validation-layer/usr/lib/x86_64-linux-gnu'),VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation');env.pop('E3_OMIT_GUEST_BYTE',None)
 cmd=[str(p/'bank-control-v3'),'/home/icasula/e3-t5-f952-20261123/capture/generic-flip_001.me1cap',str(target),str(stop)];t=time.monotonic()
 proc=subprocess.Popen(cmd,cwd=d,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 try:o,e=proc.communicate(timeout=55)
 except subprocess.TimeoutExpired:
  os.killpg(proc.pid,signal.SIGKILL);o,e=proc.communicate();raise SystemExit('repeat timeout')
 (d/'stdout.log').write_bytes(o);(d/'stderr.log').write_bytes(e);assert proc.returncode==0
 log=(o+e).decode(errors='replace');assert 'E3_COMPLETE' in log and 'VUID-' not in log and 'Validation Error' not in log
 orig=p/f'target{target}-stop{stop}'
 files=list(d.glob('*.bin'))+list(d.glob('module-d*.spv'))+[d/'resources.tsv'];assert all(q.read_bytes()==(orig/q.name).read_bytes() for q in files),'variant repeat diverged'
 vals=list(d.glob('val-d*.log'));assert len(vals)==12 and not any(q.stat().st_size for q in vals)
 rows.append(dict(target=target,stop=stop,seconds=time.monotonic()-t,compared_files=len(files),identical=True,spirv_validations=12,vulkan_errors=0));(p/'repeats.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True)
