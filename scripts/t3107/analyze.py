"""T3107: inspect available capture fields; never infer PM4 from aggregate counts."""
from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(sys.argv[1]);O=R/'out/t3107';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
root=R/'out/t3104/collection/T3049';files=sorted(p for p in root.rglob('*') if p.is_file());profile=next(p for p in files if p.name.endswith('.profile.json'));cpu=next(p for p in files if p.name.endswith('.cpu.json'))
summary=load(R/'out/t3104/capture-summary.json');assert sha(profile)==summary['profile_sha256'] and sha(cpu)==summary['cpu_sha256']
collection=load(R/'out/t3104/collection/receipt.json');assert collection['complete'] and collection['closed'];run=next(r for r in collection['runs'] if r['local'].replace('\\','/').endswith(str(profile.parent).replace('\\','/').split('/T3049/')[-1]))
for f in run['files']:
 local=profile.parent/Path(f['remote']).name;assert f['complete'] and f['verified'] and local.stat().st_size==f['bytes'] and sha(local)==f['sha256']
p=load(profile);c=load(cpu);assert p['schema']==2 and p['metadata']['mode']==6 and p['metadata']['completed_frame_marks']==3
raw=[]
for f in files:
 with f.open('rb') as fd:h=fd.read(8)
 if h[:7]==b'ME1CPv3' or h==b'ME1FRAME':raw.append(str(f))
assert not raw,'Raw transport now present: apply scripts/t3100/classify.py instead of totals-only decision'
missing=['PM4_dwords_at_admission','original_nd_nc_and_complete_DCB_CCB_descriptors','submit_admission_id_and_ticket_binding','admission_dependency_state_CE_ASC_external','scene_save_camera_witness_bound_to_capture']
tickets=[]
for e in p['ticket_counts']:
 if not e['packets']:continue
 tickets.append(dict(ticket=e['ticket'],frame=e['frame'],packets_counted=e['packets'],draws_counted=e['draws'],raw_pm4_words_available=False,complete_submit_boundaries_available=False,T3065_status='INDETERMINATE',overlap_permitted=None,wait_dependency=None,missing=missing))
assert [(r['ticket'],r['frame']) for r in tickets]==[(2,0),(3,1),(4,2)]
assert sum(r['packets_counted'] for r in tickets)==sum(o['packets'] for o in c['opcodes'])==774
# Bind the T3084 capability claim to the already-audited exact NRO and selected sink.
v=load(R/'out/t3084/receipt.json');isa=load(R/'out/t3086/receipt.json');assert isa['status']=='PASS_ISA_ONLY' and isa['nro_sha256']==v['artifacts']['T3084-manual-capture.nro']['sha256']==sha(R/'out/t3084/T3084-manual-capture.nro')
sink=load(R/'out/t3080/r0v3_capture.o.receipt.json');entry=next(x for x in v['objects'] if x['member']=='r0v3_capture.o');assert sha(R/'out/t3080/r0v3_capture.o')==entry['sha256']==sink['object']['sha256'];assert sha(R/'out/t3080/r0v3_capture.o.receipt.json')==entry['receipt_sha256']
sourcechecks=[];source={}
for e in sink['sources']+sink['headers']:
 if e['git_path'] not in ['runtime/switch/source/t2736/capture.cpp','renderer/base133/layers/01/t3077_admission.h']:continue
 data=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',e['commit']+':'+e['git_path']]);h=hashlib.sha256(data).hexdigest();assert h==e['git_blob_sha256']==e['sha256_before']==e['sha256_after'];source[e['git_path']]=data.decode();sourcechecks.append(dict(path=e['git_path'],commit=e['commit'],sha256=h))
s=source['runtime/switch/source/t2736/capture.cpp'];a=source['renderer/base133/layers/01/t3077_admission.h'];assert "r0p_configure(b[0]=='3'?6:b[0]=='2'?5:0)" in s and 'T3077::SceneFile' in s and 'const size_t base=96+48*(size_t(nd)+nc)' in a and 'size_t cap=65536' in a and 'if(copied!=total)flags|=1' in a and 'void Publish(uint64_t ticket)' in a
fieldmatrix=[dict(field=x,T3049_mode6='ABSENT',T3084_cfg1='RECORDED_WITH_EXPLICIT_CLIP_AND_LOSS_GATES') for x in missing]
result=dict(task='T3107',status='DONE_THREE_TICKETS_INDETERMINATE_NO_PM4_PAYLOAD',scene='startup/menu possible; Normandy not established',profile_sha256=sha(profile),cpu_sha256=sha(cpu),collection_receipt_sha256=sha(R/'out/t3104/collection/receipt.json'),files=[dict(name=f.name,bytes=f.stat().st_size,sha256=sha(f)) for f in files],mode=6,completed_frame_marks=3,omitted_detail_events=p['metadata']['omitted_detail_events'],omitted_detail_bytes=p['metadata']['omitted_detail_bytes'],lost_detail_chunks=p['lost_detail_chunks'],tickets=tickets,coverage=dict(observed_tickets=3,classifiable_tickets=0,indeterminate_tickets=3,eligible_tickets=None,ineligible_tickets=None,complete_submit_count=None,PM4_words=0,packets_counted_only=774),fieldmatrix=fieldmatrix,T3084=dict(nro_sha256=isa['nro_sha256'],sink_sha256=entry['sha256'],source_checks=sourcechecks,mode='cfg exact bytes 31 0a -> full raw mode0; cfg32/33 0a -> totals modes5/6 omit all detail',stores=['admission id, ticket, frame interval, original nd/nc','all ordered DCB/CCB guest addresses and admitted/captured sizes, payload offsets','copied PM4 words up to explicit per-call cap65536 bytes','CE/ASC/external and unknown/clipped flags','scene/save/camera/build/witness JSON session'],conditions=['OFF by default; scene JSON present at startup yields READY; explicit HUD Mark after loading Normandy','Oversize payload retains descriptors but sets clipped; never classify missing words','Writer chunk/SD bounds and loss/end validation remain required; three frames alone do not prove all data captured','Scene JSON is a declaration; independent witness verification remains separate'],test_recipe='scripts/t3100/classify.py CAPTURE.partial PROVENANCE.json RESULT.json'),limits=['Counts and sampled opcode IDs are not admission PM4 words or submit boundaries; do not reconstruct words from aggregates','Non-inline sampled opcode IDs are retained as observations, not converted here into complete T3065 ticket classification','No CP timing analysis; assigned separately to Investigator','No production/renderer/config changes, FTP or physical rerun'])
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['coverage'])
