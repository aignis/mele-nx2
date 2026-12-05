"""Diagnose P65 ticket ownership and sampling coverage, without altering runtime."""
import hashlib,json,pathlib,re,subprocess,importlib.util
R=pathlib.Path('V:/masseffect/me1-sw2');W=pathlib.Path(__file__).resolve().parents[2];O=R/'out/t3691';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def save(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
def blob(s):
 b=subprocess.check_output(['git','-C',str(W),'show',s['commit']+':'+s['git_path']]);assert hashlib.sha256(b).hexdigest()==s['git_blob_sha256']==s['sha256_before']==s['sha256_after'];return b.decode()
selections={k:json.loads((R/p).read_text())for k,p in [('control','out/t3613/RESTORED/link-selection.json'),('async','out/t3619/link-selection.json')]}
archives={'control':'out/t3602/libvideocore-t3602.a','async':'out/t3619/libvideocore-t3619.a'}
source_proof=[]
for label,rel in archives.items():
 a=selections[label]['archive'];assert sha(R/rel)==a.get('sha256',a.get('archive_sha256'))
# Effective archive members take precedence over inherited metadata entries.
for label,receipt,member in [('control','out/t3602/objects/backend.cpp.o.receipt.json','backend.cpp.o'),('async','out/t3620/backend.cpp.o.receipt.json','backend.cpp.o'),('control','out/t3602/objects/src__video_core__amdgpu__liverpool.cpp.o.receipt.json','src__video_core__amdgpu__liverpool.cpp.o'),('async','out/t3602/objects/src__video_core__amdgpu__liverpool.cpp.o.receipt.json','src__video_core__amdgpu__liverpool.cpp.o')]:
 r=json.loads((R/receipt).read_text());archive=R/archives[label];linux='/mnt/v/'+str(archive)[3:].replace('\\','/');b=subprocess.check_output(['wsl','-d','Ubuntu','--','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',linux,member]);assert hashlib.sha256(b).hexdigest()==r['object']['sha256'];source_proof.append(dict(label=label,archive=archives[label],member=member,object_sha256=r['object']['sha256'],receipt=receipt,archive_member_verified=True))
receipts=['out/t3602/objects/backend.cpp.o.receipt.json','out/t3620/backend.cpp.o.receipt.json','out/t3602/objects/src__video_core__amdgpu__liverpool.cpp.o.receipt.json','out/t2309-f3/lift_videoout.o.receipt.json','out/t2309-f3/lift_videocore_bridge.o.receipt.json','out/t3620/lift_videoout.o.receipt.json','out/t3620/lift_videocore_bridge.o.receipt.json','out/t3620/lift_async_present_on.o.receipt.json','out/t3264/lift_session.o.receipt.json']
terms=('WaitTicket','struct Span','WaitSubmitTicket','cp_submit_completed =','rasterizer->OnSubmit','c.wait_pending','lift_async_present_handoff','while(!handed)','while(busy)','lift_async_present_drain','lift_overlay_present','static void bridge_sink','LOCK();','present_bridge_valid','present_boundary','bool ReadPresent','inline int Boundary','lift_overlay_get_hud_lines','void Presented')
seen=set()
for receipt in receipts:
 r=json.loads((R/receipt).read_text());assert sha(R/receipt.removesuffix('.receipt.json'))==r['object']['sha256']
 if receipt not in [x.get('receipt')for x in source_proof]:assert r['object']['sha256'] in json.dumps(selections)
 entries=r['sources']+[s for s in r['headers']if s.get('git_path','').endswith(('t3059_present.h','t2004_owned_submit.h','video_core/amdgpu/liverpool.h','t8_fps_hud.h'))]
 for s in entries:
  identity=(s['commit'],s['git_path'])
  if identity in seen:continue
  seen.add(identity);t=blob(s);ls=t.splitlines();ix=set()
  for i,l in enumerate(ls):
   if any(x in l for x in terms):ix.update(range(max(0,i-2),min(len(ls),i+7)))
  source_proof.append(dict(receipt=receipt,receipt_sha256=sha(R/receipt),commit=s['commit'],path=s['git_path'],sha256=s['git_blob_sha256'],lines=[dict(line=i+1,text=ls[i])for i in sorted(ix)]))
save('selected-source-proof.json',source_proof)
p=R/'out/t3690/analysis.json';prior=json.loads(p.read_text());coverage={};tickets={}
for label in ('control','async'):
 mp=R/'out/t3687'/label/'manifest.sha256.json';m=json.loads(mp.read_text())
 for f in m['files']:
  p=R/f['local'];assert f['verified']and f['complete']and p.stat().st_size==f['bytes']and sha(p)==f['sha256']
 d=next(mp.parent.glob('*/*/emergency.log')).parent;anchor=prior['sessions'][label]['marker']['tick_ms'];samples=[]
 for line in (d/'t8-telemetry.log').read_text().splitlines():
  if 'SAMPLER seq='not in line:continue
  f=dict(re.findall(r'(\w+)=([^ ]+)',line));f['relative_ms']=int(re.search(r' tick=(\d+) SAMPLER',line)[1])-anchor;samples.append(f)
 records=[json.loads(l)for l in (d/'present-waits.jsonl').read_text().splitlines()];rr=records[1:-1];footer=records[-1]
 assert footer['dropped']==0 and footer['frames']==footer['retained']==len(rr)
 tt=[t for r in rr for t in r['tickets']];assert all(len(r['tickets'])==1 and r['stage']==5 and r['result']==0 and r['ticket_overflow']==0 for r in rr)
 assert sum(t['wait_ns']for t in tt)==sum(r['ticket_wait_ns']for r in rr)==footer['ticket_wait_ns']
 tickets[label]=dict(publications=len(rr),ticket_count=len(tt),mean_ticket_ms=sum(t['wait_ns']for t in tt)/len(tt)/1e6,mean_present_ms=sum(r['present_ns']for r in rr)/len(rr)/1e6,thread_role='synchronous submitting guest caller'if label=='control'else'async coordinator pthread run()',runtime_tid_in_trace=False)
 windows=[]
 for w in prior['sessions'][label]['bridge_windows']:
  lo,hi=w['window_ms'];inside=[s for s in samples if lo<=s['relative_ms']<=hi];invalid=[s for s in inside if s['present_bridge_valid']=='0']
  # Unchanged prefix + closed successful loss-free trace + post-activation boundaries:
  # at least one Boundary call rejected an active/incomplete invocation.
  assert all(s['present_before']==s['present_after']for s in invalid)
  pairs=[(a,b)for a,b in zip(samples,samples[1:])if lo<=a['relative_ms']<b['relative_ms']<=hi]
  retained=w['accepted_ms'];internal=sum(b['relative_ms']-a['relative_ms']for a,b in pairs)
  windows.append(dict(window_ms=[lo,hi],accepted_ms=retained,coverage_percent=retained/200,internal_bridge_rejected_ms=internal-retained,boundary_discard_ms=hi-lo-internal,invalid_boundary_samples=[{k:s[k]for k in ('seq','relative_ms','present_before','present_after','present_bridge_valid')}for s in invalid],complete_sampler_intervals=len(pairs),trace_dropped=0,reason='Both endpoints must be idle and share before/after prefix. Invalid busy endpoints exclude adjacent intervals; window-edge intervals are discarded separately. Same prefix does not prove idle.'))
 coverage[label]=windows
facts=dict(ticket_scope='Wall-clock Span around WaitSubmitTicket: submit_mutex acquisition, condition wait and scheduling until cp_submit_completed >= ticket; excludes earlier bridge/API acquisition, queue-retirement overhead and later WaitGpuIdle/output. CP completion follows coroutine destruction, EndCapture, rasterizer OnSubmit and Flush; not GPU hardware completion.',handoff='ASYNC worker acquires bridge and backend api_mutex, calls handoff inside invoke before apply_invalidations/wait_pending. Submit waits for handed, not busy=0. Thus the source permits caller return before ticket completion; scheduling can postpone actual return. P65 cannot time it.',reblocking=['Next GNM bridge capture/submit obtains bridge_lock, held by worker across the whole present including ticket wait; alternatively backend api_mutex serializes submit_gfx.','VideoOut mutators/SubmitFlip/SubmitEopFlip/combined SubmitAndFlip take admission then drain while busy; callback clears labels/pending and worker clears busy only after present.','Guest label/equeue dependencies could wait too, but these files have no per-TID wait timeline.'],trace_limits='No caller SubmitFlip enter/return, handoff, drain/bridge lock wait durations or TIDs/common timestamp correlation. Per-publication durations identify coordinator wait, not principal blocked time or amount overlapped.',missing_data='Request/ticket/publication IDs and common timestamps/TIDs for SubmitFlip return, coordinator handoff, bridge lock request/acquire and drain enter/leave; guest label wait start/end if first dependency. Existing P65 has no joint-main/frame-cpu-waits/ticket event timeline.',coverage_cause='Sampler phase relative to mark differs (first postmark +2706 vs +3376 ms). Busy Boundary samples censor adjacent intervals; there are no trace drops. Rows retain before/after IDs but not individual validity bits or active count, so exact occupancy duration is unavailable.',source_correction_T3690='T3690 used inherited backend T3493 metadata for FPS snippets. Effective control is T3602/dcb20cf5 and async is T3620/526d2c85. Verified archive bytes here; t8_fps_hud.h is identical by hash, so FPS conclusion and measured numbers unchanged.',candidate=None,savings_bound=dict(path='Only the measured WaitSubmitTicket scope, never total residual wall time.',control_wait_ceiling_ms_per_publication=tickets['control']['mean_ticket_ms'],async_coordinator_wait_ms_per_publication=tickets['async']['mean_ticket_ms'],interpretation='59.862 ms is a ceiling on removing that entire wait scope from the synchronous caller, not an achievable gain or removed CP work. Existing ASYNC moves it to coordinator; useful overlap <= min(wait, independent caller work before next dependency). That independent work and reblocking are unmeasured.',positive_savings_accredited=False,build_justified=False))
save('diagnosis.json',dict(task='T3691',tickets=tickets,coverage=coverage,facts=facts));save('receipt.json',dict(task='T3691',parent_analysis_sha256=sha(R/'out/t3690/analysis.json'),selection_sha256={k:sha(R/p)for k,p in [('control','out/t3613/RESTORED/link-selection.json'),('async','out/t3619/link-selection.json')]},outputs={n:sha(O/n)for n in ('diagnosis.json','selected-source-proof.json')},runtime_modified=False,nro_modified=False))
print(json.dumps(dict(tickets=tickets,coverage=coverage,savings_bound=facts['savings_bound']),indent=2))
