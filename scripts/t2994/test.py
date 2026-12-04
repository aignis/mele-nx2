"""Host fault/concurrency bank for the actual opt-in logger; run under WSL."""
import pathlib, re, subprocess, sys, tempfile

root = pathlib.Path(sys.argv[1]).resolve()
source = root / 'tools/switch2/t2957_marks.c'
with tempfile.TemporaryDirectory(prefix='t2994-') as tmp:
    d = pathlib.Path(tmp)
    stub = '''#include <stdint.h>
#include <pthread.h>
typedef uint64_t u64;
typedef struct { pthread_mutex_t m; } Mutex;
static void mutexLock(Mutex*m){pthread_mutex_lock(&m->m);}
static void mutexUnlock(Mutex*m){pthread_mutex_unlock(&m->m);}
static u64 armGetSystemTick(void){return 123;}
static void svcOutputDebugString(const char*s,u64 n){(void)s;(void)n;}
'''
    # Reuse the existing six-case fault bank with the real logger and host mutex.
    old = (pathlib.Path(__file__).parent / 'host_marks_test.py').read_text(encoding='utf-8-sig')
    old = old.replace("(d/'switch.h').write_text(", "(d/'unused.h').write_text(")
    old = old.replace("(d/'test.c').write_text(harness)", "(d/'switch.h').write_text(" + repr(stub) + ")\n (d/'test.c').write_text(harness)")
    old = old.replace("['cc',", "['cc','-pthread',")
    (d/'faults.py').write_text(old)
    subprocess.run([sys.executable, str(d/'faults.py'), str(source)], check=True)
    (d/'switch.h').write_text(stub)
    harness = r'''
#include <stdio.h>
#include <assert.h>
static FILE *host_open(const char*p,const char*m){(void)p;return fopen("LOG",m);}
#define fopen host_open
#include "SOURCE"
void __real___libc_init_array(void){}
static void *worker(void *arg){char tag[80];for(int i=0;i<32;i++){snprintf(tag,sizeof tag,"WORKER id=%ld item=%d",(long)arg,i);assert(T2957Mark(tag));}return NULL;}
int main(void){pthread_t t[8];for(long i=0;i<8;i++)assert(!pthread_create(&t[i],NULL,worker,(void*)i));for(int i=0;i<8;i++)assert(!pthread_join(t[i],NULL));assert(T2957MarkResult("RESULT_TEST",0xdeadbeef));assert(!T2957LogError());}
'''.replace('SOURCE', str(source)).replace('LOG', str(d/'records.log'))
    (d/'concurrent.c').write_text(harness)
    subprocess.run(['cc','-DREXGLUE_T2957_PROBE=1','-Wall','-Wextra','-Werror','-pthread','-I',str(d),str(d/'concurrent.c'),'-o',str(d/'concurrent')],check=True)
    subprocess.run([str(d/'concurrent')],check=True)
    lines=(d/'records.log').read_text().splitlines()
    assert len(lines)==257
    seen=set()
    for seq,line in enumerate(lines):
        assert re.fullmatch(r'T2957 run=7b seq='+str(seq)+r' tick=7b .+',line),line
        if seq<256:
            m=re.search(r'WORKER id=([0-7]) item=(\d+)$',line)
            assert m,line
            seen.add(tuple(map(int,m.groups())))
    assert seen=={(i,j) for i in range(8) for j in range(32)}
    assert lines[-1].endswith('RESULT_TEST result=0xdeadbeef')
    print('PASS 8 concurrent writers: 256 unique records + Result; one run, contiguous ordered seq, complete lines')
    perf=(root/'sdk/src/ui/switch_perf.cpp').read_text()
    body=perf.split('__attribute__((constructor(102))) void StartProfiler() {',1)[1].split('\n}\n',1)[0]
    entry=perf.split('void ProfilerMain(void*) {',1)[1].splitlines()[1].strip()
    assert entry=='T2957_MARK("PROFILER_MAIN_ENTER");'
    cpp=r'''
#include <cassert>
#include <string>
#include <vector>
#include <cstring>
using u64=unsigned long long;using u32=unsigned;using Result=unsigned;
static std::vector<std::string> e;static Result cr,sr;static bool early;
#define T2957_MARK(x) e.push_back(x)
#define T2957_MARK_RESULT(x,r) e.push_back(std::string(x)+":"+std::to_string(r))
#define R_SUCCEEDED(x) ((x)==0)
struct MemoryInfo{u64 addr,size;};static char _start;static u64 g_base,g_text_lo,g_text_hi;static int g_thread;
static struct{char name[32];}g_slots[1];
static int envGetMainThreadHandle(){return 1;}static void Register(int){e.push_back("REGISTER");}
static Result svcQueryMemory(MemoryInfo*m,u32*,u64){m->addr=1;m->size=2;return 0;}
static void ProfilerMain(void*){ENTRY}
static Result __real_threadCreate(int*,void(*)(void*),void*,void*,int,int,int){e.push_back("CREATE");return cr;}
static Result threadStart(int*){e.push_back("START");if(!sr&&early)ProfilerMain(nullptr);return sr;}
static void StartProfiler(){BODY
}
int main(){
 for(unsigned c: {0u,42u})for(unsigned s: {0u,43u})for(bool b: {false,true}){
 cr=c;sr=s;early=b;e.clear();StartProfiler();
 std::vector<std::string>w={"PROFILER_BEFORE","REGISTER","PROFILER_MAIN_REGISTERED","CREATE","PROFILER_CREATE_AFTER:"+std::to_string(c)};
 if(!c){w.push_back("PROFILER_START_BEFORE");w.push_back("START");if(!s&&b)w.push_back("PROFILER_MAIN_ENTER");w.push_back("PROFILER_START_AFTER:"+std::to_string(s));}
 w.push_back("PROFILER_AFTER");assert(e==w);
 if(!c&&!s&&!b){ProfilerMain(nullptr);assert(e.back()=="PROFILER_MAIN_ENTER");}
 }
}
'''.replace('ENTRY',entry).replace('BODY',body)
    (d/'order.cpp').write_text(cpp)
    subprocess.run(['c++','-Wall','-Wextra','-Werror',str(d/'order.cpp'),'-o',str(d/'order')],check=True)
    subprocess.run([str(d/'order')],check=True)
    print('PASS actual StartProfiler: create/start success/failure, entry before/after threadStart return')
