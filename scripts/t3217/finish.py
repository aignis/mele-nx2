"""Convert bank framebuffer dumps losslessly and bind visual evidence to final NRO selection."""
from pathlib import Path
import hashlib,json,struct,zlib,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3217';B=O/'visual-bank';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
delivery=json.loads((R/'out/t3216/delivery.json').read_text());assert delivery['status']=='PASS_LINK_AND_CHECK_NRO_STRUCTURE'
nro=next(f for f in delivery['files']if f['path'].endswith('.nro'));elf=next(f for f in delivery['files']if f['path'].endswith('/switch-nx2.elf'));assert sha(nro['path'])==nro['sha256']and sha(elf['path'])==elf['sha256']
r=json.loads((B/'test.json').read_text());assert len(r['results'])==1 and r['results'][0]['mode']=='complete';run=Path(r['results'][0]['run']);trace=run/'visual-trace.jsonl';events=[json.loads(line)for line in trace.read_text().splitlines()];present=[e for e in events if e['kind']=='present'];assert len(present)==3
chunk=lambda k,p:struct.pack('>I',len(p))+k+p+struct.pack('>I',zlib.crc32(k+p)&0xffffffff)
images={}
for phase,sequence in [('progress',0),('result',1),('result-hold',2)]:
 src=run/(phase+'.ppm');data=src.read_bytes();assert data.startswith(b'P6\n1280 720\n255\n');pixels=data.split(b'\n',3)[3];assert len(pixels)==1280*720*3
 scan=b''.join(b'\0'+pixels[y*1280*3:(y+1)*1280*3]for y in range(720));png=O/(phase+'.png');png.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b''));images[phase]=dict(path=str(png),sha256=sha(png),sequence=sequence)
bindings=json.loads((B/'visual-source-bindings.json').read_text());critical=['r0v3_capture.o','t3161_joint.o','lift_capture_context.o','lift_capture_exit.o']
for name in critical:assert next(row for row in bindings if row['member']==name)['matches_selected_source'],name
package=dict(task='T3217',check_nro='PASS',nro=nro,elf=elf,trace=dict(path=str(trace),sha256=sha(trace)),bank=dict(execution='bank_selected_code',nro_sha256=nro['sha256'],binary_sha256=r['binary_sha256'],sources=str(B/'visual-source-bindings.json'),sources_sha256=sha(B/'visual-source-bindings.json'),actual_nro_execution=False,mocked_components=['Synthetic gradient scene and GPU work','OS CPU measurements and sensors','Native bank framebuffer publication replaces Vulkan presentation','Default HUD=1, menu closed; exact selected overlay formatting function with mocked system readings','E2 collector bank uses 7cb1c622 with simulated CPU reads; no Horizon or physical capture']),images={k:images[k]for k in ['progress','result']},result_hold=images['result-hold'],candidate_delivery=dict(path=str(R/'out/t3216/delivery.json'),sha256=sha(R/'out/t3216/delivery.json')))
(O/'package.json').write_text(json.dumps(package,indent=2));subprocess.run([sys.executable,str(W/'scripts/t3217/collect.py'),'--package',str(O/'package.json'),'--output',str(O/'receipt.json')],check=True)
print('NRO',nro['sha256']);print('Result dwell ms',events[-1]['time_ms']-present[1]['time_ms'])
