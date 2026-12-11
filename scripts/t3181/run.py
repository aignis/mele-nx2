"""python scripts/t3181/run.py NRO SHA256 OUTPUT_DIR [--evidence MANIFEST.json]
Optional --session-command ARGV.json runs the final producer session bank first.
That bank must write the evidence manifest. Never use an old pinned-source bank
as proof of this NRO. Final producer runner and adapters remain pending.
Manifest: nro_sha256, identity_spec, segments_run, breakdown, closure, hud_images,
session_receipt. File references are absolute and remain visible in result.json.
"""
import argparse,hashlib,importlib.util,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2]
def load(task):
 p=W/'scripts'/task/'read.py';s=importlib.util.spec_from_file_location(task,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(nro,expected,out,evidence=None,command=None):
 out.mkdir(parents=True,exist_ok=True);missing=[];results={};files={};actual=sha(nro)
 report=dict(task='T3181',nro=str(nro.resolve()),nro_sha256=actual,expected_sha256=expected,status='EVIDENCE_MISSING',eligible=False,missing=missing,results=results,files=files)
 if actual!=expected:missing.append('NRO SHA mismatch')
 elif command:
  argv=json.loads(command.read_text());assert isinstance(argv,list) and argv and all(isinstance(a,str) for a in argv)
  p=subprocess.run(argv,capture_output=True,text=True);(out/'session-command.log').write_text(p.stdout+p.stderr)
  if p.returncode:missing.append('producer session command failed: '+str(p.returncode))
 if evidence and evidence.exists():
  data=json.loads(evidence.read_text());files['manifest']=dict(path=str(evidence),sha256=sha(evidence))
  if data.get('nro_sha256')!=expected:missing.append('foreign NRO evidence')
 else:data={};missing.append('final producer session evidence manifest')
 if 'joint_trace' in data:
  p=W/'scripts/t3181/joint.py';s=importlib.util.spec_from_file_location('joint_rows',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);r=m.read(data['joint_trace']);results['joint_trace']=r
  missing.extend('joint_trace: '+i['code'] for i in r['issues'])
 for key in ('identity_spec','segments_run','breakdown','closure','hud_images','session_receipt','whole_frames','frame_tail'):
  if key not in data:missing.append(key);continue
  try:
   if key=='segments_run':
    p=W/'scripts/t3129/analyze.py';s=importlib.util.spec_from_file_location('cp',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);r=m.run(data[key]);results[key]=r
    complete={t['ticket'] for c in r['captures'] for t in c['tickets'] if t['complete']}
    if len(complete)!=3:missing.append('exactly three complete CP tickets')
   elif key=='identity_spec':
    spec=json.loads(Path(data[key]).read_text());assert spec['nro_sha256']==expected and Path(spec['nro']).resolve()==nro.resolve(),'identity binary mismatch';r=load('t3168').read(spec);results[key]=r
    if not r['identity_verified'] or r['ambiguous_edges'] or r['unmapped_presentations']:missing.append('unambiguous main/presentation/ticket relations')
   elif key=='breakdown':
    r=load('t3184').run(data[key]);results[key]=r
    if not r['eligible']:missing.append('exclusive breakdown reconciliation')
   elif key=='frame_tail':
    r=load('t3195').tail(json.loads(Path(data[key]).read_text()));results[key]=r
   elif key=='whole_frames':
    reader=load('t3188');r=reader.read_original(data[key]) if Path(data[key]).suffix=='.jsonl' else reader.analyze(json.loads(Path(data[key]).read_text()));results[key]=r
    if not r['complete']:missing.append('whole-frame endpoints/thread/wait coverage')
    missing.append('T3188 real producer adapter and final cut verification pending')
   elif key=='hud_images':
    images=data[key];assert images and all(Path(i).is_file() for i in images),'missing HUD image files';files[key]=[dict(path=i,sha256=sha(i)) for i in images]
    missing.append('E3 final HUD legibility and presented_revision review')
   else:
    p=Path(data[key]);r=json.loads(p.read_text());files[key]=dict(path=str(p),sha256=sha(p));results[key]=r
    assert r['nro_sha256']==expected,'foreign binary receipt'
    if key=='session_receipt':
     assert r['stages']==['boot','menu','load','mark','drain','exit'],'missing session stage';assert r['producer_sources_verified'] is True,'unverified final sources'
    else:
     assert r['open_capture_files']==r['open_epilogue_files']==0 and r['matching_revision_presented'] is True and r['result_dwell_ms']>=2000,'closure/HUD gate failed'
     missing.append('E4 real joint writer closure verification pending')
  except (ValueError,KeyError,TypeError,OSError,AssertionError) as e:missing.append(key+': '+str(e))
 if not command and not data:missing.append('final E1/E3 objects and producer session runner')
 report['missing']=list(dict.fromkeys(missing));(out/'result.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(report['missing']),'missing requirements');return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('nro',type=Path);p.add_argument('sha256');p.add_argument('output',type=Path);p.add_argument('--evidence',type=Path);p.add_argument('--session-command',type=Path);a=p.parse_args();r=run(a.nro,a.sha256,a.output,a.evidence,a.session_command);raise SystemExit(0 if r['eligible'] else 2)





