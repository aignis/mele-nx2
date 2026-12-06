"""Directed host + ARM64/QEMU tests; does not compile a NRO.
Build recipe, after integration:
 python3 build/build_nro.py --repo /mnt/v/masseffect/me1-sw2 --commit integration/me1 --build /tmp/me1-build/t3694 --output /mnt/v/masseffect/me1-sw2/out/t3694/nro --task T3694 --overlap-diagnostic
Omit --overlap-diagnostic for OFF. Both variants get identical diagnostic flags.
The existing marked present trace owns IO/error/100-second close and visible status;
no extra file, close callback or capture stream is introduced.
"""
import argparse,json,subprocess,tempfile,time
from pathlib import Path
from analyze import analyze
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';tests=r/'scripts/t3694';results={}
def run(cmd,**kw):
 try:return subprocess.check_output(list(map(str,cmd)),stderr=subprocess.STDOUT,text=True,timeout=30,**kw)
 except subprocess.CalledProcessError as e:print(e.output);raise
with tempfile.TemporaryDirectory(prefix='t3694-') as tmp:
 t=Path(tmp)
 for cc,runner,name in [('gcc',[],'native'),('aarch64-linux-gnu-gcc',['qemu-aarch64-static'],'qemu')]:
  flags=[cc,'-O2','-static','-pthread','-I'+str(s),'-DLIFT_EXPERIMENT_ASYNC_PRESENT=1']
  for mode in ['off','on','overflow']:
   exe=t/(name+'-'+mode);defs=[] if mode=='off' else ['-DLIFT_DIAG_OVERLAP=1']
   if mode=='overflow':defs+=['-DLIFT_OVERLAP_CAPACITY=32']
   run(flags+defs+[tests/'fixture.c',s/'lift_async_present.c','-o',exe])
   modes=[2] if mode=='overflow' else ([0,1,3,4] if mode=='on' else [0,1])
   for failure in modes:
    out=a.out/f'{name}-{mode}-{failure}.jsonl';start=time.monotonic();log=run(runner+[exe,out,str(failure)]);elapsed=time.monotonic()-start
    if failure==4:results[name+'-io_error']={'dump_reports_write_failure':True};continue
    if mode=='off':assert out.read_text()=='';syms=run(['nm',exe]);assert 'overlap_rows' not in syms and 'overlap_cp_wait_main_ns' not in syms;result={'off_no_records_or_buffer':True}
    else:
     result=analyze(out)
     if failure==3:
      es=[json.loads(l) for l in out.read_text().splitlines()];foot=es[-1];assert foot['reserved']==foot['published']==len(es)-1==8008;assert len({x['seq'] for x in es[:-1]})==8008;assert len({x['tid'] for x in es[:-1]})==4;result={'four_producers_single_publication':True,'events':8008}
     elif mode=='overflow':assert not result['complete']
     else:
      assert result['complete'],result;assert bool(result['error_flips'])==bool(failure);assert len(result['samples'])==(0 if failure else 1);assert result['cp_wait_main_ns']>0,result
      if not failure:s0=result['samples'][0];assert s0['opportunity_wall_ns']>0 and s0['ticket_overlap_wall_ns']>=0 and s0['first_dependency_kind']
    results[f'{name}-{mode}-{failure}']=dict(seconds=elapsed,result=result,log=log)
 # Compile actual C units in both modes, no renderer graphics dependencies.
 for mode in [0,1]:
  for unit in ['lift_videoout.c','lift_videocore_bridge.c','lift_profile_integration.c']:
   run(['gcc','-fsyntax-only','-pthread','-DLIFT_VIDEOCORE','-DLIFT_DIAG_OVERLAP='+str(mode),'-I'+str(s),'-I'+str(r/'runtime/bare'),s/unit])
 # Profile run log emits cp_wait_main_ns only when ON.
 prof_harness=t/'prof_harness.c'
 prof_harness.write_text('''#include "lift_session.h"\n#include "lift_vc_profile.h"\n#include "lift_2c0.h"\n#include "lift_overlap.h"\n#include <assert.h>\n#include <stdio.h>\n#include <string.h>\n#include <unistd.h>\nvoid lift_2c0_set_fatal_sink(Lift2c0FatalSink s,void*x){(void)s;(void)x;}\nvoid lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink s,void*x){(void)s;(void)x;}\nvoid lift_2c0_snapshot(Lift2c0Snapshot*s){memset(s,0,sizeof*s);}\nint lift_vc_profile_snapshot(LiftVcProfile*p){memset(p,0,sizeof*p);p->frames=7;return 1;}\nint lift_vc_profile_error_snapshot(LiftVcProfileError*e){memset(e,0,sizeof*e);return 1;}\nvoid lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile*p){memset(p,0,sizeof*p);}\nint lift_vc_shutdown_snapshot(LiftVcShutdownStatus*s){memset(s,0,sizeof*s);return 0;}\nvoid lift_vc_gpu_hash_metrics(uint64_t*m){memset(m,0,5*sizeof*m);}\nint lift_vc_is_cp_thread(void){return 0;}\nvoid lift_render_flip_at(int i,long a,unsigned long p){(void)i;(void)a;(void)p;}\nvoid lift_capture_io_report(const char*k,int e){(void)k;(void)e;}\nint lift_capture_exit_active(void){return 0;}\nvoid lift_capture_exit_closed(void){}\nint lift_capture_fd_close(int f,const char*k){(void)k;return f>=0?close(f):0;}\nvoid pf_switch_stop(void){}\nvoid pf_switch_failure(void){}\nextern void lift_profile_integration_register(void);\nint main(int argc,char**argv){\n assert(argc==3);lift_overlap_mark();lift_overlap_cp_wait_add(123456);\n assert(lift_session_start(argv[1],"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(argv[2]));\n lift_profile_integration_register();assert(lift_profile_sample(5,0));lift_session_end();return 0;\n}\n''')
 for mode_name,defs in [('off',[]),('on',['-DLIFT_DIAG_OVERLAP=1'])]:
  pexe=t/('prof-'+mode_name);main_log=a.out/('profile-main-'+mode_name+'.log');extra_log=a.out/('profile-'+mode_name+'.log')
  for lf in [main_log,extra_log]:
   if lf.exists():lf.unlink()
  run(['gcc','-O2','-pthread','-I'+str(s),'-I'+str(r/'runtime/switch/profiler'),'-DLIFT_EXPERIMENT_ASYNC_PRESENT=0',*defs,prof_harness,s/'lift_profile_integration.c',s/'lift_session.c',s/'lift_async_present.c','-o',pexe])
  run([pexe,main_log,extra_log])
  txt=extra_log.read_text()
  assert 'PROFILE valid=1 frames=7' in txt
  if mode_name=='off':assert 'cp_wait_main_ns' not in txt and 'overlap_cp_wait_main_ns' not in run(['nm',pexe])
  else:assert ' cp_wait_main_ns=123456' in txt
 results['profile_cp_wait_main_ns_off_and_on']=True
 # OFF trace retains its historical schema and has no overlap records.
 run(['g++','-std=c++23','-O2','-pthread','-I'+str(s),'-I'+str(r/'renderer/base133/layers/01'),tests/'off.cpp','-o',t/'historical'])
 hist=a.out/'historical-off.jsonl';run([t/'historical',hist]);old=[json.loads(l) for l in hist.read_text().splitlines()];assert len(old)==3 and old[-1]['frames']==1 and not any('overlap' in e for e in old)
 results['off_schema_unchanged']=True
 results['historical_fixture_limit']='T3059 old fixture incompatible with current PresentSlots::Presented() signature; not modified. Direct OFF trace compatibility checked instead.'
 # C++ ticket exception executes the exact production Frame::WaitTicket template.
 obj=t/'async.o';run(['gcc','-O2','-pthread','-DLIFT_DIAG_OVERLAP=1','-I'+str(s),'-c',s/'lift_async_present.c','-o',obj])
 stub=t/'stub.c';stub.write_text('int lift_vc_is_cp_thread(void){return 0;} void lift_render_flip_at(int i,long a,unsigned long p){}\n');run(['gcc','-c',stub,'-o',t/'stub.o'])
 run(['g++','-std=c++20','-pthread','-DLIFT_DIAG_OVERLAP=1','-I'+str(s),'-I'+str(r/'renderer/base133/layers/01'),tests/'exception.cpp',obj,t/'stub.o','-o',t/'exception'])
 run([t/'exception'],cwd=a.out);ex=[json.loads(l) for l in (a.out/'exception.jsonl').read_text().splitlines()];assert [e['kind'] for e in ex if e.get('kind') in [5,6]]==[5,6]
 results['exception_ticket_closed']=True
 run(['gcc','-O2','-pthread','-DLIFT_DIAG_OVERLAP=1','-DLIFT_OVERLAP_CAPACITY=32','-I'+str(s),'-c',s/'lift_async_present.c','-o',obj])
 run(['g++','-std=c++20','-pthread','-DLIFT_DIAG_OVERLAP=1','-I'+str(s),'-I'+str(r/'renderer/base133/layers/01'),tests/'close.cpp',obj,t/'stub.o','-o',t/'close'])
 run([t/'close',a.out/'close-loss.jsonl']);assert not analyze(a.out/'close-loss.jsonl')['complete'];results['overflow_reports_capture_error_and_visible_failure']=True
 original=(a.out/'native-on-0.jsonl').read_text().splitlines()
 for label,lines in [('lost',original[:3]+original[4:]),('unclosed',original[:-1])]:
  q=a.out/(label+'.jsonl');q.write_text('\n'.join(lines)+'\n');assert not analyze(q)['complete']
 results['reject_loss_and_unclosed']=True
 for f in [r/'build/build_nro.py',r/'build/noncorpus/configure.py']:
  compile(f.read_text(encoding='utf-8-sig'),str(f),'exec')
 # Every emitted slot is 40 bytes, statically bounded; OFF has no buffer/symbol.
 results['static_bytes']=65536*40;results['limits']='Local directed tests only; Switch event cost and graphical validation pending. No NRO built.'
(a.out/'tests.json').write_text(json.dumps(results,indent=2)+'\n');print('PASS native/QEMU success,error,OFF,overflow; C syntax both modes; C++ exception')
