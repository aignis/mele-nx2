"""Original eligible T3279 telemetry + selected T3298 writer, controlled RGB pixel.
No Vulkan readback/NRO run; original telemetry is reused unchanged.
"""
from pathlib import Path
import subprocess,json,re,copy,shutil,importlib.util
from image_adapter import connect
from read import digest
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3338';B=Path('/tmp/me1-build/t3338');S=B/'source';O.mkdir(exist_ok=True);S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
run=next((R/'out/t3280/bank/d3e1ddbd0a12-normal/runs').rglob('t8-telemetry.log')).parent
mspec=importlib.util.spec_from_file_location('i',W/'scripts/t3279/read.py');m=importlib.util.module_from_spec(mspec);mspec.loader.exec_module(m);interval=m.analyze(run);assert interval['eligible'],interval
marks=set()
for p in [run/n for n in ['overlay.log','emergency.log','t8-telemetry.log']]:
 if p.exists():marks.update((int(a),int(b))for a,b in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',p.read_text(errors='replace')))
assert len(marks)==1;mark,ns=marks.pop();identity=dict(build=interval['identity'][0],run=interval['identity'][1],marker=dict(tramo=mark,timestamp_ns=ns))
selection=json.loads((R/'out/t3330/link-selection.json').read_text());row=next(x for x in selection['objects']if x['member']=='lift_capture_exit.o');rec=json.loads(Path(row['receipt']).read_text());assert digest(row['receipt'])==row['receipt_sha256'];pins=[]
for x in rec['sources']+rec['headers']:
 gp=x['git_path'];dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);data=subprocess.check_output(G+['show',x['commit']+':'+gp]);assert __import__('hashlib').sha256(data).hexdigest()==x['sha256_after'];dest.write_bytes(data);pins.append(dict(path=gp,commit=x['commit'],sha256=x['sha256_after']))
main='#include "lift_capture_exit.h"\n#include <assert.h>\n#include <stdlib.h>\nconst char*lift_session_build(void){return "'+identity['build']+'";}\nconst char*lift_session_run(void){return "'+identity['run']+'";}\nint lift_session_path(char*p,size_t n,const char*f){snprintf(p,n,"%s/%s",getenv("BANK_OUT"),f);return 1;}\nint main(void){assert(lift_capture_exit_begin(2));unsigned char pixels[4]={30,40,50,255};assert(lift_capture_image_save(pixels,1,1,0,'+str(ns)+'ull,'+str(ns+101000000000)+'ull,1));assert(lift_capture_exit_closed());}\n'
(B/'writer.c').write_text(main);cmd=['gcc','-std=c11','-D_GNU_SOURCE','-I'+str(S/'runtime/switch/source'),str(S/'runtime/switch/source/lift_capture_exit.c'),str(B/'writer.c'),'-o',str(B/'writer')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
import os
subprocess.run([str(B/'writer')],env=dict(os.environ,BANK_OUT=str(O)),check=True)
spec=dict(identity=identity,image_run=str(run),image=str(O/'scene.ppm'),receipt=str(O/'scene.json'));(O/'spec.json').write_text(json.dumps(spec,indent=2));results={'valid':connect(**spec)};assert results['valid']['accepted'],results
for case in ['foreign-expected-identity','foreign-image-receipt','foreign-telemetry']:
 q=copy.deepcopy(spec)
 if case=='foreign-expected-identity':q['identity']['run']='f'*32
 if case=='foreign-image-receipt':
  bad=json.loads((O/'scene.json').read_text());bad['run']='f'*32;target=O/(case+'.json');target.write_text(json.dumps(bad));q['receipt']=str(target)
 if case=='foreign-telemetry':
  d=O/case;d.mkdir(exist_ok=True)
  for name in ['t8-telemetry.log','overlay.log','emergency.log']:
   p=run/name
   if p.exists():(d/name).write_bytes(p.read_bytes().replace(identity['run'].encode(),b'f'*32))
  q['image_run']=str(d)
 results[case]=connect(**q);assert not results[case]['accepted'],case
(O/'result.json').write_text(json.dumps(dict(status='PASS_ORIGINAL_TELEMETRY_AND_SELECTED_WRITER',results=results,selected_writer=row,writer_inputs=pins,command=cmd,producer_gap='No missing image_run implementation identified: original T3280 sampler telemetry passes T3279; T3330 QEMU producer omits telemetry. T3298 image receipt exists. Shared scene contract consumption remains E2 work.',limits=__doc__),indent=2));(O/'spec-patch.json').write_text(json.dumps(results['valid']['spec_patch'],indent=2));print('PASS original T3279 intervals + selected T3298 image writer; expected, receipt and telemetry foreign identities rejected')
