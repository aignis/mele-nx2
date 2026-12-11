"""Selected runtime/session + OFF producer + final HUD rasterizer bank.
Synthetic time/profile/SDK/presentation; real IO, queue, reader, rasterizer and exit gates.
"""
from pathlib import Path
import subprocess,json,hashlib,importlib.util,time
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3263';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3263');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p]).decode('utf-8-sig')
# Reuse E3 visual composition generator, replacing frozen T3258 inputs with selected sources.
s=blob('b3fa9d1d','scripts/t3260/bank.py')
s=s.replace("O=R/'out/t3260'","O=R/'out/t3263'").replace("/tmp/me1-build/t3260","/tmp/me1-build/t3263")
s=s.replace("'refs/heads/entrega/3260-off-hud-contract'","'refs/heads/e2/t3263-off-final-bank'")
s=s.replace("source=blob(commit,'runtime/switch/source/lift_overlay.c');", "source=(W/'runtime/switch/source/lift_overlay.c').read_text(encoding='utf-8-sig');")
s=s.replace("fixture=blob('97315d84','scripts/t3258/fixture.c')", "fixture=(W/'scripts/t3261/fixture.c').read_text(encoding='utf-8-sig')")
s=s.replace("(B/name).write_text(blob('97315d84','runtime/switch/source/'+name))", "(B/name).write_text((W/'runtime/switch/source'/name).read_text(encoding='utf-8-sig'))")
s=s.replace("fixture=fixture.replace(' lift_capture_exit_presented_revision(200000,revision);',' bank_clock_ms=200000;bank_draw(fail?\"failure\":\"saved\",1);bank_draw(fail?\"failure-hidden\":\"saved-hidden\",0);')", "fixture=fixture.replace(' lift_capture_exit_presented_revision(200000,revision);',' bank_clock_ms=200000;bank_draw(fail?\"failure\":\"saved\",1);bank_draw(fail?\"failure-hidden\":\"saved-hidden\",0);',1)")
# Add actual writer lock contention with worker holding lock while every sample queues.
point="(B/'fixture.c').write_text(fixture)"
insert=r'''
fixture=fixture.replace('#include "lift_session.h"','#include "lift_session.c"\n#include <pthread.h>')
fixture=fixture.replace('static unsigned elapsed,finalized;','static pthread_barrier_t held,release_writer;\nstatic void* holder(void*x){(void)x;lock(&profile_lock);pthread_barrier_wait(&held);pthread_barrier_wait(&release_writer);unlock(&profile_lock);return 0;}\nstatic unsigned elapsed,finalized;')
fixture=fixture.replace(' for(elapsed=0;', ' int contend=!strcmp(argv[1],"contend");pthread_t worker;\n if(contend){pthread_barrier_init(&held,0,2);pthread_barrier_init(&release_writer,0,2);assert(!pthread_create(&worker,0,holder,0));pthread_barrier_wait(&held);}\n for(elapsed=0;')
fixture=fixture.replace('  bank_clock_ms=100000+elapsed;', '  if(contend&&elapsed==100000){assert(sampler_pending_count==21);puts("CONTENTION accepted=21 sticky_errno=0");assert(!lift_telemetry_errno());pthread_barrier_wait(&release_writer);pthread_join(worker,0);}\n  bank_clock_ms=100000+elapsed;')
fixture=fixture.replace('  lift_capture_exit_presented_revision(202000,revision);','  bank_clock_ms=202000;bank_present_previous();')
fixture=fixture.replace('  lift_capture_exit_presented_revision(200000,revision);','  bank_clock_ms=204000;bank_draw("redraw-error",0);')
fixture=fixture.replace('assert(!lift_capture_exit_poll(201999));assert(lift_capture_exit_poll(202000));','assert(!lift_capture_exit_poll(!strcmp(argv[1],"stale")?205999:201999));assert(lift_capture_exit_poll(!strcmp(argv[1],"stale")?206000:202000));')
fixture=fixture.replace('void bank_draw(const char*,unsigned);','void bank_draw(const char*,unsigned);void bank_present_previous(void);')
'''
s=s.replace(point,insert+'\n'+point)
s=s.replace("W/'runtime/switch/source'),'-I'+str(W/'renderer", "W/'runtime/switch/source'),'-I'+str(W/'renderer")
s=s.replace("B/'lift_session.c',", "")
s=s.replace("'-D_POSIX_C_SOURCE=200809L'", "'-D_POSIX_C_SOURCE=200809L','-pthread'")
s=s.replace("extern \"C\" {\nstatic unsigned mode=1;", "extern \"C\" {\nstatic T8::FpsHud::State last_draw;\nvoid bank_present_previous(){last_draw.Presented(bank_visual_now_ns());}\nstatic unsigned mode=1;")
# bank_visual_now_ns needs declaration before stale-present callback.
s=s.replace('static T8::FpsHud::State last_draw;', 'uint64_t bank_visual_now_ns();\nstatic T8::FpsHud::State last_draw;')
s=s.replace(' hud.Presented(bank_visual_now_ns());', ' last_draw=hud;hud.Presented(bank_visual_now_ns());\n printf("DRAW_REVISION label=%s drawn=%u current=%u ready=%d\\n",label,hud.drawn_exit_revision,lift_capture_exit_revision(),hud.drawn_exit_ready);')
s=s.replace("for case in ['normal','fail']:","for case in ['normal','fail','stale','contend']:")
s=s.replace("'t3260-'+version", "'t3263-'+version")
s=s.replace("fixture='97315d84'", "fixture='scripts/t3261/fixture.c with recorded bank adaptations'")
s=s.replace("subprocess.run(['g++','-Wl,--gc-sections'", "subprocess.run(['g++','-pthread','-Wl,--gc-sections'")
s=s.replace("for phase in ['progress','saving','failure' if case=='fail' else 'saved','failure-hidden' if case=='fail' else 'saved-hidden']:","for phase in ['progress','saving','failure' if case=='fail' else 'saved','failure-hidden' if case=='fail' else 'saved-hidden']+(['redraw-error'] if case=='stale' else []):")
(O/'bank-generator.py').write_text(s)
exec(compile(s,'T3263 selected joined visual bank','exec'),dict(__file__=str(W/'scripts/t3263/test.py'),__name__='__main__'))
# Feed original written SAMPLER and marker logs through unchanged OFF reader.
spec=importlib.util.spec_from_file_location('reader',W/'scripts/t2677/extract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
reports=[]
for d in sorted(O.glob('*-normal'))+sorted(O.glob('*-fail'))+sorted(O.glob('*-stale'))+sorted(O.glob('*-contend')):
 log=(d/'bank.log').read_text();run=d/next(l[4:] for l in log.splitlines() if l.startswith('DIR='));r=m.analyze(dict(run_dir=str(run),diagnostic='off'));assert r['eligible'],r['reasons'];assert all(w['seconds']==20 for w in r['windows']);assert 'RUN_END' in (run/'session.partial').read_text();assert 'LAUNCHER_CALLBACK' in log
 if d.name.endswith('-contend'):assert 'CONTENTION accepted=21 sticky_errno=0' in log
 if d.name.endswith('-stale'):assert 'old_ack_rejected=1' in log and 'DRAW_REVISION label=redraw-error' in log
 (d/'reader.json').write_text(json.dumps(r,indent=2));reports.append(dict(run=str(run),eligible=True))
result=json.loads((O/'result.json').read_text());result['off_readers']=reports;result['selection']=dict(base='427746e10808616c51526c62a866e5449bdd06f9',timer='97315d84',overlay='b3fa9d1d',producer_patch_sha256=hashlib.sha256((R/'out/t3259/producer-integration.patch').read_bytes()).hexdigest());result['source_hashes']={str(p.relative_to(W)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [W/'runtime/switch/source'/n for n in ['lift_session.c','lift_sampler_pending.h','lift_off_bench.c','lift_overlay.c','lift_capture_exit.c','runtime_lift.c']]+[W/'renderer/base133/layers/01/t8_fps_hud.h',W/'renderer/base133/layers/01/backend.cpp']};(O/'result.json').write_text(json.dumps(result,indent=2))
print('PASS selected producers/queue, OFF reader, final rasterized revision, stale ack rejection, 2s exit gates')
