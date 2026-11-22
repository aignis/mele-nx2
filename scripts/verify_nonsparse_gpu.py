"""Independent byte/contract controls for the two standalone PC probes."""
import argparse,hashlib,json,os,re,struct,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bda',type=Path,required=True);p.add_argument('--gcn',type=Path,required=True);p.add_argument('--compiled',type=Path,required=True);p.add_argument('--dispatch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--sdk-bin',type=Path,default=Path('C:/VulkanSDK/1.4.363.0/Bin'));a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
bda=a.bda.resolve();gcn=a.gcn.resolve();compiled=a.compiled.resolve();spv=compiled/'gcn-original.spv';resources=compiled/'gcn-resources.bin';raw=resources.read_bytes();assert raw[:8]==b'E3GCN002';count,push_size=struct.unpack_from('<II',raw,8);grid=struct.unpack_from('<III',raw,16);pos=28+push_size;descs=[]
for i in range(count):
 flags,address,size=struct.unpack_from('<IQQ',raw,pos);pos+=20;data=raw[pos:pos+size];pos+=size;descs.append(dict(flags=flags,guest=address,bytes=size,data=data))
assert pos==len(raw);capture=json.loads(a.dispatch.read_text());assert tuple(capture['dims'])==grid
assert [dict(guest=x['guest'],bytes=x['bytes'],written=x['flags']&1) for x in descs]==capture['buffers']
source=next(x['data'] for x in descs if not(x['flags']&3) and x['bytes']>4096)
# A second deterministic source prevents a 64-KiB-periodic fixture from hiding wrapped reads.
entropy_source=hashlib.shake_256(b'E3-f952-full-grid-source-v1').digest(len(source));entropy_raw=bytearray(raw);cursor=28+push_size
for x in descs:
 cursor+=20
 if not(x['flags']&3) and x['bytes']>4096:entropy_raw[cursor:cursor+x['bytes']]=entropy_source
 cursor+=x['bytes']
entropy_file=o/'entropy-resources.bin';entropy_file.write_bytes(entropy_raw)
(o/'entropy-fixture.json').write_text(json.dumps(dict(generator='SHAKE256',seed='E3-f952-full-grid-source-v1',source_sha256=hashlib.sha256(entropy_source).hexdigest(),resource_file_sha256=hashlib.sha256(entropy_raw).hexdigest()),indent=2))
invalid=bytearray(raw);struct.pack_into('<Q',invalid,28+push_size+4,(1<<32)-4);bad_domain=o/'invalid-domain-resources.bin';bad_domain.write_bytes(invalid)
invalid=bytearray(raw);struct.pack_into('<I',invalid,16,0xffffffff);bad_grid=o/'invalid-grid-resources.bin';bad_grid.write_bytes(invalid)
cases=[('bda-positive',bda,[],{},0,'BDA_FUNCTION_PASS'),('gcn-positive',gcn,[str(spv),str(resources)],{},0,'GCN_GPU_PASS'),('gcn-entropy-positive',gcn,[str(spv),str(entropy_file)],{},0,'GCN_GPU_PASS'),('bda-no-dispatch',bda,[],{'ME1_BDA_SKIP_DISPATCH':'1'},1,'BDA_FUNCTION_FAIL'),('bda-missing-last-entry',bda,[],{'ME1_BDA_SKIP_LAST_ENTRY':'1'},1,'BDA_FUNCTION_FAIL'),('gcn-no-dispatch',gcn,[str(spv),str(resources)],{'ME1_GCN_SKIP_DISPATCH':'1'},1,'GCN_GPU_FAIL original GCN byte comparison'),('gcn-outside-domain',gcn,[str(spv),str(bad_domain)],{},1,'GCN_GPU_FAIL resource outside guest domain'),('gcn-oversized-grid',gcn,[str(spv),str(bad_grid)],{},1,'GCN_GPU_FAIL dispatch exceeds resource extents')]
rows=[]
for name,exe,args,changes,expected,marker in cases:
 dest=o/name;dest.mkdir(exist_ok=True);env=os.environ.copy()
 for key in ['ME1_BDA_SKIP_DISPATCH','ME1_BDA_SKIP_LAST_ENTRY','ME1_GCN_SKIP_DISPATCH','VK_LAYER_ENABLES']:env.pop(key,None)
 env.update(ME1_VALIDATE_GPU='1',VK_LAYER_PATH=str(a.sdk_bin),VK_LAYER_VALIDATE_SYNC='1');env.update(changes);cmd=[str(exe),*args]
 proc=subprocess.run(cmd,cwd=dest,env=env,capture_output=True,text=True,timeout=60);text=proc.stdout+proc.stderr;(dest/'run.txt').write_text(text)
 validation_error=bool(re.search(r'Validation Error:|E3_VULKAN_VALIDATION severity=4096',text))
 passed=proc.returncode==expected and marker in text and not validation_error
 if expected==0:passed=passed and 'VALIDATION enabled=1 errors=0' in text
 if name in ['gcn-outside-domain','gcn-oversized-grid']:passed=passed and 'DEVICE' not in text
 record=dict(case=name,command=cmd,environment={k:env[k] for k in ['ME1_VALIDATE_GPU','VK_LAYER_PATH','VK_LAYER_VALIDATE_SYNC',*changes]},exit=proc.returncode,expected_exit=expected,validation_errors=validation_error,passed=passed,log=str(dest/'run.txt'))
 if name in ['gcn-positive','gcn-entropy-positive']:
  expected_source=entropy_source if name=='gcn-entropy-positive' else source
  result=(dest/'gcn-output.bin').read_bytes();equal=result==expected_source;record.update(independent_bytes_equal=equal,bytes_compared=len(result),output_sha256=hashlib.sha256(result).hexdigest(),source_sha256=hashlib.sha256(expected_source).hexdigest());record['passed'] &= equal
 rows.append(record);print(name,proc.returncode,'PASS' if record['passed'] else 'FAIL',flush=True)
(o/'results.json').write_text(json.dumps(dict(grid=grid,resources=[{k:v for k,v in x.items() if k!='data'} for x in descs],results=rows,files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in [bda,gcn,spv,resources,a.dispatch,Path(__file__),a.sdk_bin/'VkLayer_khronos_validation.json']]),indent=2))
if not all(x['passed'] for x in rows):raise RuntimeError('functional GPU verification failed')
