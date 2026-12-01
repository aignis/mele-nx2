from pathlib import Path
import zipfile,json,subprocess,time
r=Path('/mnt/v/masseffect/me1-sw2');o=r/'out/profile-owner-fix';t=Path('/tmp/me1-build/t1693/bank');t.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(r/'out/profile-lifecycle-functional-bank/bank-capture.zip') as z:z.extractall(t)
p=t/'adapter.c';s=p.read_text().replace('if(mode!=5)assert(pf_activate(NULL,0)==PF_BIND_OK);','if(mode!=5){lift_guest_context_activate(NULL);assert(!lift_host_active_context_v2);}')
s=s.replace('pf_switch_principal();\n if(mode!=5)', 'lift_guest_context_activate(&shared); /* native-main second reactivation */\n pf_switch_principal();\n if(mode!=5)')
s=s.replace('pthread_join(worker,0);','pthread_join(worker,0);\n assert(!lift_host_active_context_v2 || mode==5);')
s=s.replace(' pthread_t worker;', ' if(mode==7){assert(!lift_host_active_context_v2);pf_switch_stop();puts("PASS runtime creation failure leaves initializer unbound");return 0;}\n if(mode==5){pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,0x789,1000);}\n pthread_t worker;')
s=s.replace('if(mode==5){assert(r.conflict', 'if(mode==5){pf_sample_thread(atomic_load(&clock_ns),ui_owner);const PfSample*kept;size_t kn=pf_records(&kept);assert(kn && kept[kn-1].function==0x789 && kept[kn-1].coverage==PF_VALID);assert(r.conflict')
p.write_text(s)
cmds=json.loads((t/'commands.json').read_text());logs=[]
for i,c in enumerate(cmds[:9]):
 c=[x.replace('/tmp/me1-build/t1669',str(t)) for x in c];a=subprocess.run(c,capture_output=True,text=True);(o/('bank-build-'+str(i)+'.log')).write_text(a.stdout+a.stderr);assert a.returncode==0,a.stderr
for mode in [1,2,6,5,4,7]:
 d=o/('mode-'+str(mode)+'-'+str(time.time_ns()));d.mkdir()
 a=subprocess.run([str(t/'bank'),str(mode)],cwd=d,capture_output=True,text=True,timeout=30);(o/('bank-mode-'+str(mode)+'.log')).write_text(a.stdout+a.stderr);assert a.returncode==0,(mode,a.stdout[-2000:],a.stderr)
 logs.append({'mode':mode,'returncode':a.returncode})
(o/'bank-results.json').write_text(json.dumps({'status':'PASS','results':logs,'limits':'host mocked Horizon/GPU; accelerated clock; no physical crash resolution claim'},indent=2));print('bank PASS',logs)

# Compile the actual production handoff block against creation/start failure stubs.
src=(Path(__file__).parent/'runtime_lift.c').read_text();block=src[src.index('        static Thread t;'):src.index('        if (LIFT_STOP == 4)')]
fixture=r"""
#include <assert.h>
#include <stddef.h>
typedef int Thread;typedef int Result;
#define RUNTIME_STACK 4096
#define R_SUCCEEDED(x) ((x)==0)
#define mark(x) ((void)0)
#define markf(...) ((void)0)
static int active,create_result,start_result,started;
static void runtime_thread(void*p){}
static void lift_guest_context_activate(void*p){assert(!p&&active);active=0;}
static int threadCreate(Thread*t,void(*fn)(void*),void*a,void*b,int n,int p,int c){assert(!active);return create_result;}
static int threadStart(Thread*t){assert(!active);started++;return start_result;}
static void boundary(void){BLOCK}
int main(void){for(int i=0;i<3;i++){active=1;started=0;create_result=i==0?-1:0;start_result=i==1?-1:0;boundary();assert(!active);assert(started==(i!=0));}}
""".replace('BLOCK',block)
f=t/'boundary.c';f.write_text(fixture);subprocess.run(['gcc',str(f),'-o',str(t/'boundary')],check=True);subprocess.run([str(t/'boundary')],check=True)
(o/'creation-error-check.json').write_text(json.dumps({'status':'PASS','actual_source_block':True,'paths':['create failure','start failure','success'],'initializer_unbound_all_paths':True},indent=2))
