"""Selected renderer headers -> controlled presentation cuts + T3312 observations.
Reuses original T3330 image writer files; does not execute Vulkan/NRO or claim scene readiness.
"""
from pathlib import Path
import subprocess,json,hashlib,copy,shutil,importlib.util
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3332';B=Path('/tmp/me1-build/t3332');S=B/'source';O.mkdir(exist_ok=True);S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):Path(p).write_text(json.dumps(x,indent=2))
selection=R/'out/t3330/link-selection.json';selected=load(selection);row=next(x for x in selected['objects']if x['member']=='backend.cpp.o');rec=load(row['receipt']);pins=[]
assert sha(row['receipt'])==row['receipt_sha256'];assert sha(row['path'])==row['sha256']
for x in rec['sources']+rec['headers']:
 gp=x['git_path'];dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);data=subprocess.check_output(G+['show',x['commit']+':'+gp]);assert hashlib.sha256(data).hexdigest()==x['sha256_after'];dest.write_bytes(data);pins.append(dict(path=gp,commit=x['commit'],sha256=x['sha256_after']))
cmd=['g++','-std=c++23','-O1','-pthread','-I'+str(S/'renderer/base133/layers/01'),'-I'+str(S/'runtime/switch/source'),str(W/'scripts/t3332/producer.cpp'),'-o',str(B/'producer')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'producer')],capture_output=True,text=True);assert p.returncode==0,p.stderr;(O/'presentation-original.jsonl').write_text(p.stdout);(O/'settings-original.json').write_text(p.stderr)
original=sorted((R/'out/t3330/qemu').glob('complete-*/scene.json'))[-1];run=original.parent
joint=[json.loads(l)for l in (run/'joint-main.jsonl').read_text().splitlines()];identity=next(x['endpoint']['identity']for x in joint if x['kind']=='common_endpoint')
for name in ['scene.json','scene.ppm']:shutil.copyfile(run/name,O/name)
# Preserve source originals alongside explicit BANK-ONLY adapter envelopes.
shutil.copyfile(run/'joint-main.jsonl',O/'t3330-joint-original.jsonl')
rows=[json.loads(l)for l in p.stdout.splitlines()];cuts=[]
for q in rows:q['identity']=identity;cuts.append(dict(identity=identity,cut=q['cut'],time_ns=q['time_ns']))
(O/'presentation-cuts.jsonl').write_text(''.join(json.dumps(q)+'\n'for q in rows));(O/'cuts.jsonl').write_text(''.join(json.dumps(q)+'\n'for q in cuts))
settings=json.loads(p.stderr);write(O/'scene-receipt.json',dict(identity=identity,origin=settings['origin'],width=settings['width'],height=settings['height'],runtime_valid=settings['runtime_valid'],scope='unclassified_pass_fixture',physical_scene_verified=False))
spec=dict(identity=identity,scope='controlled_renderer_bank_not_NRO',original_qemu_directory=str(run))
for k,n in [('cuts','cuts.jsonl'),('presentation_cuts','presentation-cuts.jsonl'),('image','scene.ppm'),('image_receipt','scene.json'),('scene_receipt','scene-receipt.json')]:spec[k]=dict(path=str(O/n),sha256=sha(O/n))
write(O/'spec.json',spec)
s=importlib.util.spec_from_file_location('extension',W/'scripts/t3332/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);results={};r=m.read(spec);assert r['evidence_valid'] and not r['scene_coverage'];results['valid']=r
for case in ['missing-image','foreign-image','missing-cuts','foreign-cuts','missing-C3','foreign-cut-endpoint']:
 q=copy.deepcopy(spec)
 if case=='missing-image':q['image']['path']=str(O/'absent.ppm')
 if case=='missing-cuts':q['cuts']['path']=str(O/'absent.jsonl')
 if case=='foreign-image':
  bad=load(O/'scene.json');bad['run']='f'*32;target=O/(case+'.json');write(target,bad);q['image_receipt']=dict(path=str(target),sha256=sha(target))
 if case in ['foreign-cuts','missing-C3','foreign-cut-endpoint']:
  bad=copy.deepcopy(cuts)
  if case=='foreign-cuts':bad[1]['identity']['run']='f'*32
  if case=='missing-C3':bad.pop()
  if case=='foreign-cut-endpoint':bad[1]['time_ns']+=1
  target=O/(case+'.jsonl');target.write_text(''.join(json.dumps(x)+'\n'for x in bad));q['cuts']=dict(path=str(target),sha256=sha(target))
 r=m.read(q);assert not r['evidence_valid'],case;results[case]=r
write(O/'result.json',dict(status='PASS_BANK_CONTRACT_ONLY',results=results,selected_backend=row,selection_sha256=sha(selection),producer_inputs=pins,command=cmd,coverage={'bank_connection_missing':['T3330 producer uses placeholder presentation snapshot and scene observe; this fixture validates controlled connection only','shared T3299 reader has no validator for presentation_cuts/scene_receipt'], 'NRO_implementation_present':['selected T3312 backend contains T3298 GPU readback and coherent settings endpoint'], 'NRO_implementation_missing':['No selected renderer hook emitting per-RV_FRAME presentation-cut originals identified; needs explicit hookup before full diagnostic acceptance'], 'unknown':['runtime settings provider availability not accredited by this bank','physical scene/save/camera readiness remains unaccredited']},limits=__doc__))
print('PASS selected renderer originals/contracts: valid accepted; missing/foreign image and missing/foreign/missing-C3 cuts rejected; scene_coverage remains false')
