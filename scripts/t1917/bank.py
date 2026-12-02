from pathlib import Path
import zipfile,json,subprocess,time,shutil
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/t1917-profiler133';o.mkdir(exist_ok=True);t=Path('/tmp/me1-build/t1917-bank');t.mkdir(parents=True,exist_ok=True)
s=Path(__file__).parent/'sources'
with zipfile.ZipFile(r/'out/profile-lifecycle-functional-bank/bank-capture.zip') as z:z.extractall(t)
for n in ['profiler.c','profiler.h','capture.h','driver_profile.h','switch_capture.c']:shutil.copyfile(s/n,t/'src/runtime/switch/profiler'/n)
p=t/'adapter.c';v=p.read_text().replace('if(mode!=5)assert(pf_activate(NULL,0)==PF_BIND_OK);','if(mode!=5){lift_guest_context_activate(NULL);assert(!lift_host_active_context_v2);}')
v=v.replace('if(mode==5){assert(r.conflict','if(mode==5){assert(r.conflict')
v=v.replace('threadWaitForExit(Thread*t){pthread_join(t->id,0);}', 'threadWaitForExit(Thread*t){assert(!pthread_join(t->id,0));joined++;}')
v=v.replace('static unsigned created,mode,writes;', 'static unsigned created,mode,writes,joined;')
v=v.replace('pthread_join(worker,0);','pthread_join(worker,0);assert(joined==2);')
# An authentic fatal precedes the competing principal; START must not overwrite it.
v=v.replace('pthread_t worker;','if(mode==8)pf_switch_failure();\n pthread_t worker;').replace('if(mode!=5)', 'if(mode!=5&&mode!=8)').replace('if(mode==5){assert(r.conflict','if(mode==5||mode==8){assert(r.conflict').replace('assert(last.reason==PC_START);','assert(last.reason==(mode==8?PC_FATAL:PC_START));')
# Both modes keep UI bound. Ordinary reentry and callback checks remain unchanged.
session=(r/'out/128c-crash-ab/A/runtime/switch/source/lift_session.c').read_text();start=session.index('void lift_session_end(void)');end=session.index('int lift_session_start',start);body=session[start:end].replace('lift_session_end','bank_session_end')
for name in ['unlock','lock','session_line','session_path_line','telemetry_error']:body=__import__('re').sub(r'\b'+name+r'\(', 'bank_'+name+'(',body)
wrapper=r"""
#include <errno.h>
static int session_ending,session_active=1,sample_lock,profile_lock,writer_busy,telemetry_fd=-1,session_log_fd=-1;static const char*session_path="mock";
static void bank_lock(int*x){(void)x;assert(joined==2);}static void bank_unlock(int*x){(void)x;assert(joined==2);}
static void bank_telemetry_error(const char*x,int e){(void)x;(void)e;assert(0);}
static int bank_session_line(const char*x,int fd){(void)x;(void)fd;assert(joined==2);return 1;}
static int bank_session_path_line(const char*p,const char*x){(void)p;(void)x;assert(joined==2);return 1;}
"""
v=v.replace('int main(',wrapper+body+'int main(').replace('hud();pf_switch_stop();\n pthread_join','hud();bank_session_end();\n pthread_join')
p.write_text(v)
cmds=json.loads((t/'commands.json').read_text());results=[]
for i,c in enumerate(cmds[:9]):
 c=[x.replace('/tmp/me1-build/t1669',str(t)) for x in c];p=subprocess.run(c,capture_output=True,text=True);(o/('build-'+str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
for mode in [1,2,6,5,4,8]:
 d=o/('mode-'+str(mode)+'-'+str(time.time_ns()));d.mkdir();p=subprocess.run([str(t/'bank'),str(mode)],cwd=d,capture_output=True,text=True,timeout=30);(d/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stdout[-2500:],p.stderr);results.append(dict(mode=mode,rc=p.returncode))
(o/'bank-results.json').write_text(json.dumps(dict(status='PASS',results=results,limits=['host mocks Horizon/GPU','synthetic accelerated45s','session sink bodies inherited from bank; final selection still E2','mode8 fatal before conflicting principal retained','joins verified before caller can close session']),indent=2));print('PASS',results)

cmd=['gcc','-std=c11','-pthread','-I'+str(s),str(Path(__file__).parent/'tests/owner.c'),str(s/'profiler.c'),'-o',str(t/'owner')]
subprocess.run(cmd,check=True);subprocess.run([str(t/'owner')],check=True);print('PASS owner generation conflict retirement reentry')

q=json.loads((o/'bank-results.json').read_text());q['owner_generation_retirement_reentry']='PASS';q['source_order_session_stop_before_session_ending']=True;q['dynamic_actual_session_end_waits_before_lock_and_RUN_END']='PASS'
v=(r/'out/128c-crash-ab/A/runtime/switch/source/lift_session.c').read_text();f=v[v.index('void lift_session_end(void)'):v.index('int lift_session_start',v.index('void lift_session_end(void)'))] if 'int lift_session_start' in v else v[v.index('void lift_session_end(void)'):];assert f.index('pf_switch_stop();')<f.index('session_ending')
(o/'bank-results.json').write_text(json.dumps(q,indent=2))
