#!/usr/bin/env python3
"""Prove native AArch64 export, zero-translation import and variant fallback."""
import argparse,hashlib,json,re,struct,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for name in ['build','profile','request','source-log','output']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();a.output.mkdir(exist_ok=False);exe=a.build/'arm-export';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();exe_sha=sha(exe);profile_sha=sha(a.profile)
request=(a.request/'request.bin').read_bytes();h=struct.unpack_from('<8s4I4Q2I',request);assert h[0]==b'T241REQ1' and h[1:3]==(1,3);start=struct.unpack_from('<3I',request,64);assert start[0]>0
trace=[]
for line in a.source_log.read_text().splitlines():
 m=re.search(r'T241_BIND (before|after) stage=(\d+) logical=(\d+) hash=([0-9a-f]+)(?: permutation=\d+)? bindings=(\d+),(\d+),(\d+)',line)
 if m:trace.append({'where':m[1],'stage':int(m[2]),'logical':int(m[3]),'hash':int(m[4],16),'bindings':list(map(int,m.group(5,6,7)))})
i=next(i for i,v in enumerate(trace) if v['where']=='before' and v['hash']==h[6] and v['bindings']==list(start));assert i>0 and trace[i-1]['where']=='after' and trace[i-1]['stage']==0 and trace[i-1]['bindings']==list(start)
rows=[]
for name,mode,source,target in [('export','export',a.request,a.output/'valid'),('hit','consume',a.request,a.output/'valid'),('make-incompatible','incompatible',a.output/'valid',a.output/'incompatible'),('fallback','consume',a.request,a.output/'incompatible')]:
 c=['/usr/bin/qemu-aarch64-static',str(exe),mode,str(a.profile),str(source),str(target)]
 with (a.output/(name+'.log')).open('w') as f:code=subprocess.run(c,stdout=f,stderr=f,timeout=180).returncode
 log=(a.output/(name+'.log')).read_text();assert code==0,(name,log);assert sha(exe)==exe_sha and sha(a.profile)==profile_sha
 rows.append({'case':name,'command':c,'rc':code,'exe_sha256':exe_sha,'log':log});print(name,log.strip(),flush=True)
assert 'hit=0 translations=1' in rows[0]['log'];assert 'hit=1 translations=0 reject=none' in rows[1]['log'];assert 'T235_PACKAGE accepted' in rows[1]['log'];assert 'T235_PACKAGE accepted' in rows[3]['log'] and 'hit=0 translations=1 reject=variant-state-or-bindings' in rows[3]['log']
spv=next((a.output/'valid').glob('*.spv')).read_bytes()[80:];spv_sha=hashlib.sha256(spv).hexdigest()
for path in [a.output/'valid.consumed.spv',a.output/'incompatible.consumed.spv']:assert sha(path)==spv_sha
(a.output/'module.spv').write_bytes(spv)
validator=Path('/home/icasula/e1-shader-prep-local/spirv-tools/usr/bin/spirv-val');c=[str(validator),'--target-env','vulkan1.3',str(a.output/'module.spv')]
with (a.output/'spirv-val.log').open('w') as f:code=subprocess.run(c,stdout=f,stderr=f).returncode
assert code==0,(a.output/'spirv-val.log').read_text()
result={'pass':True,'switch_validated':False,'profile_sha256':profile_sha,'request_sha256':sha(a.request/'request.bin'),'shader_code_sha256':hashlib.sha256(request[-h[5]*4:]).hexdigest(),'source_binding_chain':trace[i-1:i+2],'exe_sha256':exe_sha,'spv_sha256':spv_sha,'spv_words':len(spv)//4,'cases':rows,'validator_command':c,'validator_rc':code}
(a.output/'result.json').write_text(json.dumps(result,indent=2));print('PASS export/hit/fallback with same AArch64 executable; SPIRV identical and valid')
