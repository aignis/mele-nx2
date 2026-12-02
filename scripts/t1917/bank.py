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
p.write_text(v)
cmds=json.loads((t/'commands.json').read_text());results=[]
for i,c in enumerate(cmds[:9]):
 c=[x.replace('/tmp/me1-build/t1669',str(t)) for x in c];p=subprocess.run(c,capture_output=True,text=True);(o/('build-'+str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
for mode in [1,2,6,5,4,8]:
 d=o/('mode-'+str(mode)+'-'+str(time.time_ns()));d.mkdir();p=subprocess.run([str(t/'bank'),str(mode)],cwd=d,capture_output=True,text=True,timeout=30);(d/'run.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stdout[-2500:],p.stderr);results.append(dict(mode=mode,rc=p.returncode))
(o/'bank-results.json').write_text(json.dumps(dict(status='PASS',results=results,limits=['host mocks Horizon/GPU','synthetic accelerated45s','session sink bodies inherited from bank; final selection still E2','mode8 fatal before conflicting principal retained','joins verified before caller can close session']),indent=2));print('PASS',results)

cmd=['gcc','-std=c11','-pthread','-I'+str(s),str(Path(__file__).parent/'tests/owner.c'),str(s/'profiler.c'),'-o',str(t/'owner')]
subprocess.run(cmd,check=True);subprocess.run([str(t/'owner')],check=True);print('PASS owner generation conflict retirement reentry')
