"""Replay original T3330 ledger endpoints through renderer hook; controlled presentation outcomes.
No clock endpoints invented; not a new physical or full-session measurement.
"""
from pathlib import Path
import subprocess,json,shutil,copy,importlib.util
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3333';B=Path('/tmp/me1-build/t3333-replay');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
run=sorted((R/'out/t3330/qemu').glob('complete-*/scene.json'))[-1].parent
raw=[json.loads(l)for l in (run/'joint-main.jsonl').read_text().splitlines()];eps=[x for x in raw if x.get('kind')=='common_endpoint'];assert [x['cut']for x in eps]==[0,1,2,3]
id=eps[0]['endpoint']['identity'];points=[]
for x in eps:
 e=x['endpoint'];i=e['identity'];points.append('{'+','.join(str(v)for v in [e['thread']['generation'],i['marker']['tramo'],i['marker']['timestamp_ns'],e['before_tick'],e['after_tick'],e['cpu_ticks'],e['clock']['frequency_hz'],e['thread']['handle'],e['thread']['tid'],i['generation'],i['epoch'],3,e['cpu_rc']])+'}')
source='#include "t3333_present_cuts.h"\n#include <cassert>\nstatic LiftClockPoint points[]={'+','.join(points)+'};static unsigned current;\n'
source+='extern "C" uint64_t lift_capture_reserved_id(){return '+str(id['marker']['timestamp_ns'])+';}\n'
source+='extern "C" const char* lift_session_build(){return "'+id['build']+'";}\nextern "C" const char* lift_session_run(){return "'+id['run']+'";}\n'
source+='extern "C" int lift_frame_clock_endpoint(uint64_t capture,uint64_t cut,LiftClockPoint*p){if(cut!=current||capture!=points[current].capture)return 0;*p=points[current];return 1;}\n'
source+='int main(){for(current=0;current<4;current++){LiftVcProfile p{};assert(T8::Profile::snapshots.PublishOutcome(p,1,current+1,1,1,current+1,false,true,current+1));T3333::Observe();T3333::Observe();}assert(T3333::used==4);T3333::Write(stdout);}\n'
(B/'replay.cpp').write_text(source);cmd=['g++','-std=c++23','-O1','-pthread','-I'+str(W/'renderer/base133/layers/01'),'-I'+str(W/'runtime/switch/source'),str(B/'replay.cpp'),'-o',str(B/'replay')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'replay')],capture_output=True,text=True);assert p.returncode==0,p.stderr;(O/'presentation-original.jsonl').write_text(p.stdout)
for name in ['scene.json','scene.ppm','joint-main.jsonl']:shutil.copyfile(run/name,O/name)
# Scene/settings remain explicitly separate unclassified T3312 fixture evidence.
scene=json.loads((R/'out/t3332/scene-receipt.json').read_text());assert scene['identity']==id;shutil.copyfile(R/'out/t3332/scene-receipt.json',O/'scene-receipt.json')
s=importlib.util.spec_from_file_location('r',W/'scripts/t3332/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
spec=dict(identity=id,scope=__doc__)
for k,n in [('cuts','joint-main.jsonl'),('presentation_cuts','presentation-original.jsonl'),('image','scene.ppm'),('image_receipt','scene.json'),('scene_receipt','scene-receipt.json')]:spec[k]=dict(path=str(O/n),sha256=m.digest(O/n))
(O/'spec.json').write_text(json.dumps(spec,indent=2));results={'valid':m.read(spec)};assert results['valid']['evidence_valid'],results
for case in ['foreign-identity','altered-cut','missing-cut']:
 q=copy.deepcopy(spec);rows=[json.loads(l)for l in p.stdout.splitlines()]
 if case=='foreign-identity':rows[1]['endpoint']['identity']['run']='f'*32
 if case=='altered-cut':rows[1]['cut']=99
 if case=='missing-cut':rows.pop(1)
 target=O/(case+'.jsonl');target.write_text(''.join(json.dumps(x)+'\n'for x in rows));q['presentation_cuts']=dict(path=str(target),sha256=m.digest(target));results[case]=m.read(q);assert not results[case]['evidence_valid'],case
(O/'result.json').write_text(json.dumps(dict(status='PASS_RENDERER_ORIGINAL_ENDPOINT_REPLAY',results=results,command=cmd,source_original=str(run/'joint-main.jsonl'),limitations=[__doc__,'image_run remains a separate requirement','No physical scene_ready evidence; no NRO execution']),indent=2));print('PASS renderer hook uses original endpoints once; changed identity/cut and missing cut rejected')
