"""Prepare two substitutions and receipt-based ten-consumer gate; no link."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3203';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3203-writer');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
writer='runtime/switch/source/t3161_joint.cpp';pin=subprocess.check_output(G+['rev-parse','e1/t3187-frame-accounting'],text=True).strip();target=B/writer;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(subprocess.check_output(G+['show',pin+':'+writer]));patch=subprocess.check_output(G+['diff','b2866f62^','b2866f62','--',writer]);(O/'joint-writer.patch').write_bytes(patch)
p=subprocess.run(G+['apply','--unsafe-paths','--directory='+str(B),'-'],input=patch,capture_output=True);assert p.returncode==0,p.stderr.decode()
preview=O/'t3161_joint.cpp.preview';preview.write_bytes(target.read_bytes());text=preview.read_text();assert 'FILE* f=lift_capture_io_open(path,"wx")' in text and 'error|=lift_capture_io_close(f)!=0' in text and 'lift_capture_io_fail("joint_main_path"' in text
buf=json.loads((R/'out/t3199/verification.json').read_text());assert sha(buf['object'])==buf['sha256']
selected={};origins={}
for task,manifest in [('E1','out/t3183-build/handoff.json'),('helpers','out/t3177/handoff.json'),('E3','out/t3169/receipt.json')]:
 d=json.loads((R/manifest).read_text());objects=d.get('objects',d.get('rebuilt_helpers',[]))
 for obj in objects:selected[obj['member']]=obj;origins[obj['member']]=manifest
ready=R/'out/t3204/objects.json'
if ready.exists():
 for obj in json.loads(ready.read_text())['objects']:
  if obj.get('status')=='PASS_COMPILED_SNAPSHOTS952':selected[obj['member']]=obj;origins[obj['member']]='out/t3204/objects.json'
backend=json.loads((R/'out/t3161-joint-build/handoff.json').read_text())['objects'][0];assert backend['member']=='backend.cpp.o';selected[backend['member']]=backend;origins[backend['member']]='out/t3161-joint-build/handoff.json'
member='src__video_core__buffer_cache__buffer_cache.cpp.o';selected[member]=dict(member=member,path=buf['object'],sha256=buf['sha256'],receipt=str(R/'out/t3199/buffer_cache.receipt.json'),receipt_sha256=buf['receipt_sha256']);origins[member]='out/t3199/verification.json'
contract=json.loads((R/'out/t3177/handoff.json').read_text())['contract'];rows=[]
for name in contract['mandatory_members']:
 obj=selected.get(name);row=dict(member=name,selected=obj,origin=origins.get(name),status='MISSING')
 if obj:
  assert sha(obj['path'])==obj['sha256'] and sha(obj['receipt'])==obj['receipt_sha256']
  rec=json.loads(Path(obj['receipt']).read_text());headers={h['git_path']:h['git_blob_sha256'] for h in rec['headers'] if h.get('git_path') in contract['headers']};bad={k:dict(actual=v,expected=contract['headers'][k]) for k,v in headers.items() if v!=contract['headers'][k]};row.update(status='HEADER_MATCH' if headers and not bad else 'HEADER_INCOMPATIBLE',snapshot_headers=headers,header_mismatch=bad)
 rows.append(row)
report=dict(task='T3203',status='SUBSTITUTIONS_PREPARED_PRELINK_BLOCKED',buffer_substitution=selected[member],writer_delta=dict(commit='b2866f62',base_module_commit=pin,patch=str(O/'joint-writer.patch'),preview=str(preview),preview_sha256=sha(preview),object_pending=True),joint_main_inventory=dict(path='joint-main.jsonl',required_stream_count=1,open='lift_capture_io_open once',close='lift_capture_io_close once',path_failure='lift_capture_io_fail once',deferred='wait for pending PresentEnd before Finish',whole_mode_total='Must be set from final E3 stream inventory, not assumed3'),snapshots=rows,run_link_allowed=all(r['status']=='HEADER_MATCH' for r in rows) and False,missing=['E1/E3 final generated receipts for every consumer','Compile final writer source with E4 delta and register its single stream','Final archive check.py pass before run-link'],ELF=None,check_nro='NOT_RUN')
parity=R/'out/t3206/receipt.json'
if parity.exists():
 proof=json.loads(parity.read_text());chosen=proof['selected_object'];assert proof['result']=='PASS_INPUT_PARITY' and all(r['match'] for r in proof['checks']) and sha(chosen['path'])==chosen['sha256'];report['writer_delta'].update(object_pending=False,object=chosen,parity_receipt=str(parity),parity_sha256=sha(parity),final_T3192_revalidation_pending=True)
combined=R/'out/t3208/handoff.json'
if combined.exists():
 ready=json.loads(combined.read_text());chosen=next(r for r in ready['objects'] if r['member']=='t3161_joint.o');assert sha(chosen['path'])==chosen['sha256'] and sha(chosen['receipt'])==chosen['receipt_sha256'];report['writer_delta'].update(object=chosen,final_T3192_revalidation_pending=False,combined_handoff=str(combined))
(O/'prelink.json').write_text(json.dumps(report,indent=2)+'\n');print('Prepared buffer + E4 writer delta; joint-main counted once');print([(r['member'],r['status']) for r in rows])




