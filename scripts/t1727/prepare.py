import json,hashlib,subprocess,difflib,shutil,datetime
from pathlib import Path
ROOT=Path('V:/masseffect/me1-sw2'); OUT=ROOT/'out/variant-C-profiler-only';OUT.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads((ROOT/p).read_text())
def evidence(p):
 b=(ROOT/p).read_bytes();return dict(path=p,sha256=sha(b),bytes=len(b))
def members(p):
 b=(ROOT/p).read_bytes();assert b[:8]==b'!<arch>\n';i=8;result={};names=b''
 while i<len(b):
  h=b[i:i+60];n=int(h[48:58]);name=h[:16].decode().strip();data=b[i+60:i+60+n];i+=60+n+(n%2)
  if name=='//':names=data;continue
  if name=='/':continue
  if name.startswith('/') and name[1:].isdigit():name=names[int(name[1:]):].split(b'/\n',1)[0].decode()
  else:name=name.rstrip('/')
  if name:result[name]=sha(data)
 return result
basepath='out/128b-on133-driver-profile-prepared/receipt.json';base=read(basepath)
prov=read('out/128c-profile-visible-prepared/provenance-assessment.json');full=read('out/profile-lifecycle-fix/compose-recipe.json')
a=read('out/128c-crash-ab/compose-A.json');b=read('out/128c-crash-ab/compose-B.json')
basear='out/128b-driver-profile/libguest_profiler_switch.a';car='out/128c-profile-visible-prepared/libguest_profiler_switch-128c.a'
bm,cm=members(basear),members(car);assert sha((ROOT/basear).read_bytes())==base['effective_archives'][basear]
assert sha((ROOT/car).read_bytes())==read('out/128c-profile-visible-prepared/verification.json')['artifacts']['profiler_archive']['sha256']
changed={k:dict(base=bm.get(k),candidate=v) for k,v in cm.items() if bm.get(k)!=v}
assert set(changed)=={'profiler.c.o','switch_capture.c.o'}
sources=[]
for src in ['runtime/switch/profiler/profiler.c','runtime/switch/profiler/profiler.h','runtime/switch/profiler/switch_capture.c','runtime/switch/profiler/capture.h','runtime/switch/profiler/driver_profile.h']:
 texts=[]
 for label,commit in [('base',base['profiler_128b_commit']),('128c',full['code_commit'])]:
  data=subprocess.check_output(['wsl','-d','Ubuntu','--','git','-C','/home/icasula/e1-spin-fastpath/src','show',commit+':'+src]);dest=OUT/'sources'/label/src;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);texts.append(data.decode())
  if label=='128c':assert sha(data)==full['sources']['files'][src]
  sources.append(dict(source=src,commit=commit,label=label,snapshot=dest.relative_to(ROOT).as_posix(),sha256=sha(data)))
 patch=''.join(difflib.unified_diff(texts[0].splitlines(True),texts[1].splitlines(True),fromfile='base/'+src,tofile='128c/'+src));dest=OUT/'diffs'/(Path(src).name+'.patch');dest.parent.mkdir(exist_ok=True);dest.write_text(patch)
objects=[]
for name,item in full['c_objects'].items():
 ev=evidence(item['path']);assert ev['sha256']==item['sha256'];objects.append(dict(name=name,**ev,source=item['source'],source_sha256=item['source_sha256'],scope={'profiler.o':'C: bind tracing and registry locking','switch_capture.o':'MIXED B/C: must split','lift_session.o':'A: exclude complete replacement','lift_overlay.o':'B: exclude complete replacement'}[name]))
recipe=dict(schema='me1-compose-recipe-v1',task='T1727 (resto del profiler)',variant='C',ready=False,status='PREPARATION_ONLY_REQUIRES_SPLIT',control=evidence(basepath),control_nro=base['NRO'],control_elf=base['ELF'],reference_exclusive=True,comparison_inputs=[evidence(p) for p in ['out/128c-profile-visible-prepared/verification.json','out/128c-profile-visible-prepared/provenance-assessment.json','out/profile-lifecycle-fix/compose-recipe.json','out/128c-crash-ab/compose-A.json','out/128c-crash-ab/compose-B.json','out/128c-crash-ab/A.patch','out/128c-crash-ab/B.patch']],sources=sources,comparison_objects=objects,profiler_archive=dict(base=evidence(basear),base_members=bm,candidate=evidence(car),candidate_members=cm,changed_members=changed),effective_128c_delta=prov['e1_changed_objects_verified_by_hash'],ab_partition=dict(A=['lift_session.o','src__video_core__buffer_cache__buffer_cache.cpp.o'],B=['lift_overlay.o','switch_capture.c.o (HUD/status/mark subset)'],C=['profiler.c.o','switch_capture.c.o (bind dump/first fatal subset)']),planned_changes=[dict(target='profiler.c.o',source='runtime/switch/profiler/profiler.c',scope='128c delta: bounded PfBindTrace[512], trace_bind calls on activate/deactivate/conflict, registry locking of previous-current deactivation, pf_bind_trace accessor; requires profiler.h PfBindTrace declaration',existing_object=full['c_objects']['profiler.o'],selection='NOT_SELECTED; existing receipt schema gap retained'),dict(target='switch_capture.c.o',source='runtime/switch/profiler/switch_capture.c',scope='Start from exact base source snapshot. Port first_fatal_caller/owner/ns, fatal_published, pf_switch_failure first-event logging and writer PfBindTrace dump after pd_dump only.',separation_required=True,exclude='Do not port mark_attempted/visible_reason, pf_switch_reason, pf_switch_mark_result, mark admission/result changes, visible/status/reason updates or lift_pf_open IO change. Keep base HUD/mark semantics.',output_object=None,output_sha256=None)],preserve=dict(runtime=base['runtime'],corpus_hashes=base['corpus_hashes'],archives=base['effective_archives'],configs=base['configs']),excluded=['complete 128c switch_capture object/archive','A runtime and renderer replacement','B overlay and switch_capture replacement','guest_context/bind lifecycle owner fixes from 136','barrier/renderer performance variants','driver dc civac/dc cvac','CPU or clock changes'],pending=['Review split source against saved base and 128c diffs; source not implemented in this task','Commit split sources and identity checks before any authorized compilation','Obtain compile_wrapper provenance for new objects; historical custom receipt does not accredit full provenance','If later authorized: replace only profiler.c.o and split switch_capture.c.o in exact base archive, verify all other member hashes','If later authorized: clean link, check_nro, review and ISA, physical validation'],operations=dict(compilation=False,link=False,ftp=False),causality='No crash cause attributed. Bind and first-fatal traces are diagnostic deltas; no physical validation of C.',global_provenance='NOT_ACCREDITED; inherited conserved by hash only',disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']},timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(OUT/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
print(json.dumps(dict(output=str(OUT/'compose-recipe.json'),ready=recipe['ready'],changed_members=list(changed),sources=len(sources),verified_objects=len(objects),disk_free_bytes=recipe['disk_free_bytes'])))
