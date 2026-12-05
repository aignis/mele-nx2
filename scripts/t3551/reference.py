"""Prepare immutable composition/last-physical-run contrast; no new-run polling."""
import hashlib,json,re
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3551';O.mkdir(exist_ok=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def load(p):return json.loads(p.read_text())
def ref(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
def win(s):return Path(s.replace('/mnt/v/','V:/'))
spec=load(R/'out/t3433/T3264-legacy-spec.json');manifest=R/spec['manifest'];verified=[]
for f in load(manifest)['files']:
 p=R/f['local'];assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];verified.append(ref(p))
run=Path(spec['local_run']);session=(run/'session.partial').read_text();assert 'RUN_BEGIN build='+spec['build']+' run='+spec['run'] in session;assert 'RUN_END build='+spec['build']+' run='+spec['run'] in session
nro=R/'out/t3264/T3264-OFF-ME1.nro';assert sha(nro)=='92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f';assert nro.read_bytes()[64:80].hex()==spec['build']
selected={t:load(R/('out/'+t+'/link-selection.json')) for t in ['t3264','t3490']};a,b=(selected[t]['selected']['switch']for t in ['t3264','t3490']);removed=set(a)-set(b);added=set(b)-set(a);changed=[p for p in set(a)&set(b) if a[p]!=b[p]];assert removed=={selected['t3264']['archive']['archive']} and added=={selected['t3490']['archive']['archive']} and not changed
for p,h in a.items():
 if p in b:assert h==b[p]
logs={}
for p in run.glob('*.log'):
 lines=p.read_text(errors='replace').splitlines();progress=[dict(line=i+1,text=l[:500])for i,l in enumerate(lines)if re.search(r'RUN_|RV_FRAME|SAMPLER seq=|OFF.*DONE|GUEST|Vulkan|vk_instance|ME1|OVERLAY MARK',l)]
 logs[p.name]=dict(total_lines=len(lines),last_progress=progress[-3:])
result=dict(task='T3551',status='REFERENCE_READY_WAITING_E4_CURRENT_ORIGINALS',last_accredited_T3264_physical_run=spec,manifest=ref(manifest),verified_files=len(verified),nro=ref(nro),same_current_control_bytes=True,off_events=[json.loads(l)for l in (run/'off-autobench.jsonl').read_text().splitlines()],last_progress_by_file=logs,composition=dict(common_selected_inputs=len(set(a)&set(b)),changed_common_inputs=changed,removed=sorted(removed),added=sorted(added),blackbox_archive_delta=load(R/'out/t3490/isolation.json')['changed_archive_members'],interpretation='Runtime, overlay, session and every selected input outside the renderer archive identical by selection hash. Need current fault PC and exact uploaded/run identity before attributing crash to shared inputs or Blackbox.'),next_minimal_check='Once E4 supplies verified originals, bind build/run to exact NRO; identify earliest error and last progress per log. Resolve crash PC/backtrace against that NRO ELF/map; contrast with this successful same-byte T3264 run. No new performance run or runtime change.',limits=['This is an accredited successful reference, not a diagnosis of the newly reported crash.','Selection identity does not prove SD/environment/save/cache/configuration identity.','No current original inspected or polled; no comparison of physical crashes yet.'])
(O/'reference.json').write_text(json.dumps(result,indent=2));print(json.dumps(dict(status=result['status'],verified_files=len(verified),build=spec['build'],run=spec['run'],common_selected_inputs=result['composition']['common_selected_inputs'],same_current_control_bytes=True)))
