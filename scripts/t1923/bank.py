from pathlib import Path
import zipfile,json,subprocess,time,shutil
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/t1923-profiler133';o.mkdir(exist_ok=True);t=Path('/tmp/me1-build/t1923-bank');t.mkdir(parents=True,exist_ok=True)
s=Path(__file__).parent.parent/'t1917/sources'
with zipfile.ZipFile(r/'out/profile-lifecycle-functional-bank/bank-capture.zip') as z:z.extractall(t)
for n in ['profiler.c','profiler.h','capture.h','driver_profile.h','switch_capture.c']:shutil.copyfile(s/n,t/'src/runtime/switch/profiler'/n)
shutil.copyfile(Path(__file__).parent/'sources/switch_capture.c',t/'src/runtime/switch/profiler/switch_capture.c')
shutil.copyfile(r/'out/128-normandy-profile-runtime/source/lift_overlay.c',t/'src/runtime/switch/source/lift_overlay.c')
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
# Drive the actual overlay chord/navigation instead of assigning the selected row.
v=v.replace('ui.open=1;ui.selected=3;', 'uint32_t chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS;lift_overlay_input(&ui,chord,1);lift_overlay_input(&ui,chord,1000000001ULL);assert(ui.open);lift_overlay_input(&ui,0,1000000002ULL);for(unsigned j=0;j<3;j++){lift_overlay_input(&ui,OVERLAY_DOWN,1000000003ULL+j*2);lift_overlay_input(&ui,0,1000000004ULL+j*2);}assert(ui.selected==3);')
v=v.replace('const PfSample*s;assert(!pf_records(&s));','const PfSample*s;if(mode==1){atomic_fetch_add(&clock_ns,120*PF_SECOND);usleep(10000);assert(!strcmp(pf_switch_status(),\"ARMED\"));}assert(!pf_records(&s));')
v=v.replace('assert(!pf_records(&s));','assert(!pf_records(&s));printf("ACTIVATION ARMED count=0 owner=%llx\\n",(unsigned long long)guest_owner);')
v=v.replace('assert(last.state==PC_COMPLETE&&last.ticks>0);','{assert(last.state==PC_COMPLETE&&last.ticks>0&&last.count>0&&last.actual_start_ns>=last.start_ns);printf("ACTIVATION COMPLETE marker=%llu ticks=%llu count=%llu start=%llu actual=%llu end=%llu hz=%llu duration=%llu\\n",(unsigned long long)last.marker,(unsigned long long)last.ticks,(unsigned long long)last.count,(unsigned long long)last.start_ns,(unsigned long long)last.actual_start_ns,(unsigned long long)last.end_ns,(unsigned long long)last.hz,(unsigned long long)last.duration_ns);}')
p.write_text(v)
cmds=json.loads((t/'commands.json').read_text());results=[]
for i,c in enumerate(cmds[:9]):
 c=[x.replace('/tmp/me1-build/t1669',str(t)) for x in c]
 if c[0]=='gcc':c[0]='aarch64-linux-gnu-gcc'
 elif c[0]=='g++' and '-c' in c:c[0]='/usr/lib/llvm-19/bin/clang++';c[1:1]=['--target=aarch64-linux-gnu','-isystem','/usr/include/x86_64-linux-gnu/c++/13','-fno-exceptions','-fno-rtti']
 elif c[0]=='g++':c[0]='aarch64-linux-gnu-gcc';c+=['/usr/aarch64-linux-gnu/lib/libstdc++.so.6']
 p=subprocess.run(c,capture_output=True,text=True);(o/('build-'+str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
for mode in [1,2,6,5,4,8]:
 d=o/('mode-'+str(mode)+'-'+str(time.time_ns()));d.mkdir();p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(t/'bank'),str(mode)],cwd=d,capture_output=True,text=True,timeout=30);(d/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stdout[-2500:],p.stderr);results.append(dict(mode=mode,rc=p.returncode))
(o/'bank-results.json').write_text(json.dumps(dict(status='PASS_AARCH64_QEMU',results=results,limits=['AArch64 QEMU: mocked Horizon/GPU; accelerated clock; no physical timing claim','synthetic accelerated45s','session sink bodies inherited from bank; final selection still E2','mode8 fatal before conflicting principal retained','joins verified before caller can close session']),indent=2));print('PASS',results)

cmd=['aarch64-linux-gnu-gcc','-std=c11','-pthread','-I'+str(s),str(Path(__file__).parent.parent/'t1917/tests/owner.c'),str(s/'profiler.c'),'-o',str(t/'owner')]
subprocess.run(cmd,check=True);subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(t/'owner')],check=True);print('PASS owner generation conflict retirement reentry')

q=json.loads((o/'bank-results.json').read_text());q['owner_generation_retirement_reentry']='PASS';q['armed_after_120s_without_mark']='PASS';q['CXX_adapter']='Clang19 target AArch64, installed GCC13 config headers, Linux AArch64 libstdc++ runtime';q['source_order_session_stop_before_session_ending']=True;q['dynamic_actual_session_end_waits_before_lock_and_RUN_END']='PASS'
v=(r/'out/128c-crash-ab/A/runtime/switch/source/lift_session.c').read_text();f=v[v.index('void lift_session_end(void)'):v.index('int lift_session_start',v.index('void lift_session_end(void)'))] if 'int lift_session_start' in v else v[v.index('void lift_session_end(void)'):];assert f.index('pf_switch_stop();')<f.index('session_ending')
(o/'bank-results.json').write_text(json.dumps(q,indent=2))

print('QEMU AArch64: actual ON overlay and C producer bodies; mocked Horizon/GPU; Clang target A64 with installed GCC13 C++ config headers; no performance claim')
