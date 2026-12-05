"""Bind retained bank pictures to final selected object receipts without claiming NRO execution."""
from pathlib import Path
import argparse,json,hashlib,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',default='V:/masseffect/me1-sw2');p.add_argument('--selection');p.add_argument('--nro');a=p.parse_args();R=Path(a.root);O=R/'out/t3497';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def local(p):return Path(p.replace('/mnt/v/','V:/')) if str(R).startswith('V:') else Path(p.replace('V:/','/mnt/v/'))
def bound(p):return dict(path=str(p),sha256=sha(p))
bank=json.loads((O/'bank/result.json').read_text());sources=json.loads((O/'bank-sources.json').read_text());images=[]
for i in bank['images']:
 q=local(i['path']);assert sha(q)==i['sha256'];images.append(dict(i,path=str(q),origin='T3497 regenerated bank; synthetic time/SDK/profile/presentation'))
for case in ['normal','fail','stale','contend']:
 log=(O/'bank'/('3e1a735c0907-'+case)/'bank.log').read_text();assert 'LAUNCHER_CALLBACK' in log;assert 'DRAW progress-hidden menu=0 mode=0' in log;assert 'DRAW '+('failure' if case=='fail' else 'saved')+'-hidden menu=0 mode=0' in log
selection=Path(a.selection) if a.selection else R/'out/t3490/link-selection.json';nro=Path(a.nro) if a.nro else R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro';checks=[];binding=None
if selection.exists() and nro.exists():
 x=json.loads(selection.read_text());rows=list(x.get('objects',[]));ar=x.get('archive',{});be=ar.get('backend')
 if be and not any(r['member']=='backend.cpp.o' for r in rows):rows.append(dict(be,member='backend.cpp.o'))
 wanted={'lift_overlay.o','lift_off_bench.o','lift_autobench.o','lift_capture_exit.o','lift_session.o','backend.cpp.o'}
 for name in sorted(wanted):
  row=next((r for r in rows if r.get('member')==name),None)
  if not row:checks.append(dict(member=name,match=False,reason='missing selected receipt'));continue
  assert sha(local(row['path']))==row['sha256'];assert sha(local(row['receipt']))==row['receipt_sha256'];rec=json.loads(local(row['receipt']).read_text());units={u.get('git_path'):u for u in rec['sources']+rec['headers']}
  for s in sources:
   if (name=='backend.cpp.o' and s['path'].endswith('t8_fps_hud.h')) or (name!='backend.cpp.o' and s['path'].endswith(name.replace('.o','.c'))):
    u=units.get(s['path']);checks.append(dict(member=name,path=s['path'],bank_sha256=s['sha256'],selected_sha256=u.get('sha256_after') if u else None,match=bool(u and u['sha256_after']==s['sha256']),object=bound(local(row['path'])),receipt=bound(local(row['receipt']))))
 binding=dict(nro=bound(nro),selection=bound(selection));copies=[]
 for i in images:
  target=R/'out/png'/('t3497-'+sha(nro)[:12]+'-'+Path(i['path']).name.removeprefix('t3497-reference-'));shutil.copyfile(i['path'],target);copies.append(dict(i,path=str(target),bank_original=i['path']))
 images=copies
status='PREPARED_BANK_FINAL_SELECTION_PENDING' if binding is None else ('BOUND_BANK_SELECTED_VISUAL_SOURCES_MATCH' if checks and all(c['match'] for c in checks) else 'BOUND_BANK_SOURCE_DIFFERENCES_EXPLICIT')
result=dict(task='T3497',status=status,bank=bound(O/'bank/result.json'),bank_sources=bound(O/'bank-sources.json'),binding=binding,checks=checks,images=images,manual_inspection='progress-hidden, saved-hidden and failure-hidden: legible at 1280x720; menu closed; no clipping of essential text',hud_path=['lift_off_bench_status -> lift_overlay_get_hud_lines -> T8::FpsHud::State::UpdateAndRasterize','backend output_buffer -> swapchain.Present -> State::Presented -> lift_capture_exit_presented_revision'],limits=['Bank clock, profile, SDK, scene and presentation are controlled; no NRO or Horizon execution','Backend/swapchain route checked by selected source identity only; bank acknowledges presentation through callback','No physical auto-return or integral runtime PASS','Context and timing values in pictures are synthetic; no performance measurement'])
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(status,len(images),'images; final checks',len(checks))
