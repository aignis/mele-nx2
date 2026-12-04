"""Preserve success and eighth-writer failure images, bound to T3228, from own bank outputs."""
from pathlib import Path
import hashlib,json,struct,zlib,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3237';B=O/'visual-bank';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
delivery=json.loads((R/'out/t3232/delivery.json').read_text());assert delivery['status']=='PASS_LINK_AND_CHECK_NRO_STRUCTURE'
nro=next(f for f in delivery['files']if f['path'].endswith('.nro'));elf=next(f for f in delivery['files']if f['path'].endswith('/switch-nx2.elf'));assert nro['path']==str(R/'out/t3232/T3158-T3232-ME1.nro')and nro['sha256']=='6aa0dcba25e0b43d13c5fc94bda47e8355467a3472d1f1ed43674b5450fcb0e3';assert sha(nro['path'])==nro['sha256']and sha(elf['path'])==elf['sha256']
r=json.loads((B/'test.json').read_text());failure=json.loads((B/'failure-result.json').read_text());assert len(r['results'])==1 and failure['status']=='PASS_EIGHTH_WRITER_IO_FAILURE'
bindings=json.loads((B/'visual-source-bindings.json').read_text())
for name in ['r0v3_capture.o','t3161_joint.o','lift_capture_context.o','lift_capture_exit.o','t3187_frame.o']:assert next(row for row in bindings if row['member']==name)['matches_selected_source'],name
chunk=lambda k,p:struct.pack('>I',len(p))+k+p+struct.pack('>I',zlib.crc32(k+p)&0xffffffff)
reports=[]
for case,run in [('success',Path(r['results'][0]['run'])),('frame-failure',Path(failure['run']))]:
 trace=run/'visual-trace.jsonl';events=[json.loads(line)for line in trace.read_text().splitlines()];present=[e for e in events if e['kind']=='present'];assert len(present)==3;images={}
 for phase,sequence in [('progress',0),('result',1),('result-hold',2)]:
  data=(run/(phase+'.ppm')).read_bytes();assert data.startswith(b'P6\n1280 720\n255\n');pixels=data.split(b'\n',3)[3];assert len(pixels)==1280*720*3
  scan=b''.join(b'\0'+pixels[y*1280*3:(y+1)*1280*3]for y in range(720));png=O/(case+'-'+phase+'.png');png.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b''));images[phase]=dict(path=str(png),sha256=sha(png),sequence=sequence)
 package=dict(task='T3237',case=case,check_nro='PASS',nro=nro,elf=elf,trace=dict(path=str(trace),sha256=sha(trace)),bank=dict(execution='bank_selected_code',nro_sha256=nro['sha256'],binary_sha256=r['binary_sha256'],sources=str(B/'visual-source-bindings.json'),sources_sha256=sha(B/'visual-source-bindings.json'),actual_nro_execution=False,mocked_components=['Synthetic scene/GPU, OS CPU endpoints and sensors','Native bank framebuffer publication replaces Vulkan presentation','Default HUD=1, menu closed; exact selected formatter and HUD rasterizer']),images={k:images[k]for k in ['progress','result']},result_hold=images['result-hold'])
 (O/(case+'-package.json')).write_text(json.dumps(package,indent=2));output=O/(case+'-receipt.json');subprocess.run([sys.executable,str(W/'scripts/t3237/collect.py'),'--package',str(O/(case+'-package.json')),'--output',str(output)],check=True);report=json.loads(output.read_text());report['exit']=events[-1];reports.append(report);print(case,'dwell',report['dwell_ms'],'streams',events[-1]['finished_streams'],'error',events[-1]['error_code'])
result=dict(task='T3237',status='BOTH_CASES_DWELL_PASS_LEGIBILITY_PENDING',nro=nro,cases=reports,helper_source=json.loads((O/'helper-source.json').read_text()),source_bindings=bindings,fault=failure,scope='Actual selected eight-writer control/formatter in QEMU; simulated hardware and native software framebuffer; NRO not executed.')
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(nro['sha256'])
