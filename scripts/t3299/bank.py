"""Compile selected T3280 joint/frame writers with injected SDK endpoints; no NRO.
CPU/OS/time and RV_FRAME dispatch are fixture inputs, JSON writers/ledger real.
"""
import subprocess,json,hashlib,importlib.util,copy
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3299';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3299');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
selection=load(R/'out/t3280/link-selection.json')['selected']['switch'];provenance=[]
for base,name in [('t3216','t3161_joint'),('t3228','t3187_frame')]:
 obj=R/'out'/base/(name+'.o');assert selection[str(obj)]==sha(obj)
 recpath=obj.with_name(obj.name+'.receipt.json');rec=load(recpath)
 for r in rec['sources']+rec['headers']:
  if r.get('origin')!='git':continue
  blob=subprocess.check_output(G+['show',r['commit']+':'+r['git_path']]);p=B/name/Path(r['git_path']).name;p.parent.mkdir(exist_ok=True)
  if p.exists():assert p.read_bytes()==blob, str(p)
  p.write_bytes(blob)
 provenance.append(dict(object=str(obj),sha256=sha(obj),receipt=str(recpath),receipt_sha256=sha(recpath),sources=rec['sources']))
commands=[]
for name,src in [('t3161_joint',B/'t3161_joint/t3161_joint.cpp'),('t3187_frame',B/'t3187_frame/t3187_frame.cpp'),('fixture',W/'scripts/t3299/fixture.cpp')]:
 inc=B/('t3187_frame' if name=='fixture' else name)
 cmd=['g++','-std=c++20','-pthread','-I'+str(inc),'-I'+str(B/'t3161_joint'),'-c',str(src),'-o',str(B/(name+'.o'))];commands.append(cmd)
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
cmd=['g++','-pthread',*[str(B/(n+'.o')) for n in ['t3161_joint','t3187_frame','fixture']],'-o',str(B/'bank')];commands.append(cmd)
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
s=importlib.util.spec_from_file_location('jointread',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);results=[]
for case in ['normal','missing-C3','alias']:
 d=O/case;d.mkdir(exist_ok=True)
 for name in ['joint-main.jsonl','frame-cpu-waits.jsonl']:
  p=d/name
  if p.exists():p.rename(d/(name+'.previous'))
 p=subprocess.run([str(B/'bank'),case],cwd=d,capture_output=True,text=True);assert p.returncode==0,p.stderr
 identity=loadlines=lambda p:[json.loads(l)for l in p.read_text().splitlines()]
 ident=loadlines(d/'joint-main.jsonl')[0];events=dict(identity=ident,selected_tickets=[102,103,104],events=loadlines(d/'events.jsonl'));(d/'tail.json').write_text(json.dumps(events))
 (d/'session.log').write_text('RUN_BEGIN build='+ident['build']+' run='+ident['run']+'\n');(d/'overlay.log').write_text('OVERLAY MARK tramo=1 ts=1000\n')
 # A minimal NRO identity header fixture; no execution or real NRO claim.
 header=bytearray(96);header[16:20]=b'NRO0';header[64:80]=bytes.fromhex(ident['build']);(d/'identity-header.nro').write_bytes(header)
 spec=dict(nro=str(d/'identity-header.nro'),nro_sha256=sha(d/'identity-header.nro'),build=ident['build'],run=ident['run'],marker=ident['marker'],capture=1000,generation=1,session_log=str(d/'session.log'),overlay_log=str(d/'overlay.log'),joint_trace=str(d/'joint-main.jsonl'),frame_trace=str(d/'frame-cpu-waits.jsonl'),event_trace=str(d/'tail.json'),cp_binding_role=2)
 r=m.read(spec);(d/'spec.json').write_text(json.dumps(spec,indent=2));(d/'result.json').write_text(json.dumps(r,indent=2))
 if case=='normal':
  assert r['core_complete'],r
  assert all(f['presentation']['admitted_not_waited'] for f in r['frames'])
  assert r['frames'][0]['waits']['ticket']>0 and r['frames'][1]['waits']['ticket']>0
  assert all(f['cp_cpu_ns'] is not None for f in r['frames']) and not r['complete'] and r['overlap_ns'] is None
 else:assert not r['core_complete'],case
 results.append(dict(case=case,core_complete=r['core_complete'],complete=r['complete'],issues=r['issues']))
(O/'bank.json').write_text(json.dumps(dict(status='PASS',selected_writers=provenance,command=cmd,cases=results,scope='Real receipt-selected joint/frame JSON writers and exclusive ledger; injected SDK CPU/time, admission/presentation/RV_FRAME events, synthetic NRO identity header. No real CP backend/GPU/Horizon execution; scene and per-cut outcomes pending E1/E3.'),indent=2));print('PASS selected writers: distinct admission/wait, cross-cut wait, missing C3, thread alias; full coverage remains incomplete')


