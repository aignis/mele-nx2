"""ARM local proof: actual STALL sampler + real YP reader + existing discriminator.
No NRO. The existing partial/debug backend is exercised through RAM stdio stubs.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
from check_yield_stall_log import validate,FIELDS,checksum
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
src=root/'runtime/switch/source';bare=root/'runtime/bare';commands=[]
def run(cmd,name,env=None):
 r=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45,env=env)
 (out/(name+'.txt')).write_bytes(r.stdout);commands.append({'command':list(map(str,cmd)),'exit':r.returncode,'log':name+'.txt'})
 assert r.returncode==0,(name,r.stdout[-2500:]);return r.stdout

def function(text,name):
 m=re.search(r'^(?:static )?(?:void|int) '+name+r'\([^;]*?\) \{',text,re.M);assert m,name
 pos=m.end();depth=1
 while depth:
  depth+=(text[pos]=='{')-(text[pos]=='}');pos+=1
 return text[m.start():pos]+'\n'
text=(src/'lift_nro_io.c').read_text()
# Reuse the existing runner's exact trace extraction, without executing its CLI.
runner=(root/'scripts/check_pm4_yield_probe.py').read_text()
ns={'re':re};exec(runner[runner.index('def extract_function'):runner.index('def build(')],ns)
(out/'trace.c').write_text(ns['trace_source'](src/'lift_nro_io.c'))
(out/'import_map.h').write_text('''#pragma once
#include <stdint.h>
#include <stddef.h>
typedef struct { const char *nid,*resolved_name; } Me1Import;
const Me1Import *me1_import_by_entry(uint64_t);
int me1_apply_function_imports(uint8_t *,size_t);
''')
original=(root/'runtime/switch/test/test_pm4_yield_probe.c').read_text()
original=original.replace('#include "../source/lift_dispatch.c"','#include "'+str(src/'lift_dispatch.c')+'"')
needle=' coherent();assert(lift_hle_observer_read(-1,&h)==LIFT_HLE_VALID);';assert original.count(needle)==1
original=original.replace(needle,' persistence_sample();'+needle)
needle=' if(h.value.event==YP_REENTRY)reentries++;';assert original.count(needle)==1
original=original.replace(needle,needle+'\n if(h.value.event==YP_REJECT)persistence_sample();')
needle=' me1_threads_init(LIFT_TLS_OFF);';assert original.count(needle)==1
original=original.replace(needle,' persistence_sample();'+needle)
harness='static void persistence_sample(void);\n#define main discriminator_main\n'+original+'\n#undef main\n'
harness+=r'''
#include <stdarg.h>
#include "lift_yield_persist.h"
typedef uint32_t Handle;typedef uint32_t Result;
enum {InfoType_ThreadTickCount,TickCountInfo_Total,DIAG_SLOTS=64,PERF_WORKER_RECORDS=128};
typedef struct {uint64_t flip,wall_ns,cpu_ticks;uint32_t cpu_rc;int32_t result;unsigned mark;} WorkerMark;
static uint64_t g_blocks[DIAG_SLOTS]={9},g_last_block[DIAG_SLOTS],g_worker_marks_written=1;
static WorkerMark g_worker_marks[PERF_WORKER_RECORDS]={{.flip=3,.mark=3}};
static unsigned char g_ring_lock,g_flush_lock;
static char persisted[4096][640];static unsigned rows,opens,fail_at,debug_calls;
static uint64_t tick,capture_tick;
static int in_capture,only_valid;
static struct {int status;LiftYieldSnapshot live,fiber;LiftHleSnapshot hle;} expected[128];
static unsigned expected_count;
static void append(const char *s){assert(rows<4096&&strlen(s)<640);strcpy(persisted[rows++],s);}
static void progress(void){char b[256];snprintf(b,sizeof b,"COMBINED_PROGRESS build=PERSIST_LOCAL hle=%u switches=%u submitflip=3 visual=unverified",lift_hle_calls,lift_thread_switches);append(b);}
static uint64_t armGetSystemTick(void){return ++tick;}
static uint64_t armGetSystemTickFreq(void){return 31250000;}
static Result svcGetInfo(uint64_t *v,unsigned type,Handle h,unsigned sub){(void)type;(void)sub;assert(h==77);*v=1234;return 0;}
static void ring_unlock(void){__atomic_clear(&g_ring_lock,__ATOMIC_RELEASE);}
static void flush_unlock(void){__atomic_clear(&g_flush_lock,__ATOMIC_RELEASE);}
unsigned lift_review_submitflips(void){return 3;}
static void svcOutputDebugString(const char *p,unsigned long n){(void)p;(void)n;assert(!in_capture&&tick>capture_tick);tick+=100;debug_calls++;}
static FILE *mock_open(const char *p,const char *m){(void)p;assert(!strcmp(m,"a")&&!in_capture&&tick>capture_tick);opens++;return fail_at==opens?NULL:(FILE *)(uintptr_t)0x123;}
static int mock_print(FILE *f,const char *format,...){assert(f==(FILE *)(uintptr_t)0x123&&!strcmp(format,"%s\n"));va_list a;va_start(a,format);const char *s=va_arg(a,const char *);append(s);if(!strncmp(s,"STALL_END ",10))progress();va_end(a);return 1;}
static int mock_flush(FILE *f){assert(f==(FILE *)(uintptr_t)0x123);return 0;}
static int mock_close(FILE *f){assert(f==(FILE *)(uintptr_t)0x123);return 0;}
#define LIFT_STR(x) "local"
#define LIFT_NAME local
#define fopen mock_open
#define fprintf mock_print
#define fflush mock_flush
#define fclose mock_close
'''
harness+=function(text,'write_partial_sink')+function(text,'lift_early_mark_try')
harness+='\n#undef fopen\n#undef fprintf\n#undef fflush\n#undef fclose\n'
harness+=r'''
static int read_for_persist(LiftYieldSnapshot *l,LiftYieldSnapshot *f,LiftHleSnapshot *h){
 assert(expected_count<128);in_capture=1;capture_tick=tick;int status=lift_yp_capture(l,f,h);in_capture=0;
 expected[expected_count++]=(typeof(expected[0])){.status=status,.live=*l,.fiber=*f,.hle=*h};return status;
}
#define lift_yp_capture read_for_persist
'''
harness+=function(text,'lift_stall_observer_sample')+'\n#undef lift_yp_capture\n'
harness+=r'''
static void persistence_sample(void){
 if(only_valid){LiftYieldSnapshot l,f;LiftHleSnapshot h;if(lift_yp_capture(&l,&f,&h)!=1)return;}
 progress();for(unsigned i=0;i<14;i++)lift_stall_observer_sample(77,"PERSIST_LOCAL");progress();
}
int main(int argc,char **argv){
 only_valid=getenv("PERSIST_VALID_ONLY")!=NULL;
 const char *fail=getenv("PERSIST_FAIL_AT");if(fail)fail_at=(unsigned)atoi(fail);
 const char *locked=getenv("PERSIST_LOCKED");if(locked)g_flush_lock=1;
 append("COMBINED_BOOT build=PERSIST_LOCAL entry=0x80 visual=unverified");
 append("COMBINED_INIT_MAIN build=PERSIST_LOCAL");append("COMBINED_RUNTIME_THREAD build=PERSIST_LOCAL");
 append("COMBINED_CONTEXT build=PERSIST_LOCAL same_main=1 cpu=0x1234 quota=1000");
 int r=discriminator_main(argc,argv);assert(!r);progress();
 for(unsigned i=0;i<rows;i++)puts(persisted[i]);
 for(unsigned i=0;i<expected_count;i++){
  printf("EXPECTED seq=%u status=%d live_generation=%llu fiber_generation=%llu hle_generation=%llu",i+1,expected[i].status,(unsigned long long)expected[i].live.generation,(unsigned long long)expected[i].fiber.generation,(unsigned long long)expected[i].hle.generation);
#define EXP_YP(n) printf(" yp_" #n "=%llu",(unsigned long long)expected[i].live.value.n);
  LIFT_YP_FIELDS(EXP_YP)
#undef EXP_YP
#define EXP_HLE(n) printf(" hle_" #n "=%llu",(unsigned long long)expected[i].hle.value.n);
  LIFT_HLE_FIELDS(EXP_HLE)
#undef EXP_HLE
  printf("\n");
 }
 assert(locked?g_flush_lock==1:g_flush_lock==0);
 if(locked)assert(opens==0);
 printf("PERSIST_TEST_PASS samples=%u lines=%u opens=%u debug_calls=%u lock_preserved=%u\n",expected_count,rows,opens,debug_calls,locked!=NULL);
 return 0;
}
'''
(out/'harness.c').write_text(harness)
common=['aarch64-linux-gnu-gcc','-O2','-static','-pthread','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-variable','-I'+str(src),'-I'+str(bare),'-I'+str(out)]
binary=out/'persist.elf'
run([*common,'-DLIFT_GFX','-DLIFT_YIELD_PROBE','-DLIFT_YIELD_PROBE_TEST','-DLIFT_HLE_OBSERVER','-DLIFT_PM4_TEST','-DLIFT_STALL_OBSERVER',out/'harness.c',out/'trace.c',src/'lift_threads.c',src/'lift_pm4_queue.c',bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S','-Wl,--gc-sections','-o',binary],'build')
reports={};classifications=set()
for mode in [0,1,2,3,4,5,6,7,8,9]:
 data=run(['qemu-aarch64-static','-cpu','max',binary,str(mode)],'mode'+str(mode));report=validate(data,'PERSIST_LOCAL')
 expect={int(d['seq']):d for d in ({k:int(v) for k,v in re.findall(r'(\w+)=([0-9]+)',line)} for line in data.decode().splitlines() if line.startswith('EXPECTED '))}
 for row in report['samples']:
  e=expect[row['seq']];assert row['reader_status']==e['status']
  assert row['values']=={k:e[k] for k in FIELDS},('payload roundtrip',mode,row['seq'])
  classifications.add(row['classification'])
 reports[str(mode)]=report
assert {'unknown','busy_or_moved','callback_pm4','shim_body','shim_prefix','shim_epilogue','io_crumb'}<=classifications,classifications
# Complete-observability path as well as valid groups retaining unknown/busy.
import os
valid_data=run(['qemu-aarch64-static','-cpu','max',binary,'3'],'valid-only',dict(os.environ,PERSIST_VALID_ONLY='1'))
valid_report=validate(valid_data,'PERSIST_LOCAL');assert valid_report['status']=='COMPLETE_YIELD_LOG' and not valid_report['unavailable'];reports['valid-only']=valid_report
expect={int(d['seq']):d for d in ({k:int(v) for k,v in re.findall(r'(\w+)=([0-9]+)',line)} for line in valid_data.decode().splitlines() if line.startswith('EXPECTED '))}
for row in valid_report['samples']:assert row['values']=={k:expect[row['seq']][k] for k in FIELDS}
# Mutation controls preserve other content; repair checksums when testing semantics.
positive=(out/'mode3.txt').read_text();cases=[]
def reject(name,text):
 assert text!=positive,('mutation was inert',name)
 path=out/(name+'.partial');path.write_text(text)
 try:validate(text.encode(),'PERSIST_LOCAL')
 except (ValueError,UnicodeError) as e:cases.append({'case':name,'rejected':True,'reason':str(e)})
 else:raise AssertionError('accepted '+name)
lines=positive.splitlines();capture=next(i for i,l in enumerate(lines) if l.startswith('YIELD_CAPTURE ') and ' status=1 ' in l)
end=next(i for i in range(capture,len(lines)) if lines[i].startswith('YIELD_END '));dataindex=capture+1
for name,index in [('missing-capture',capture),('missing-data',dataindex),('missing-yield-end',end)]:reject(name,'\n'.join(lines[:index]+lines[index+1:])+'\n')
reject('duplicate-data','\n'.join(lines[:dataindex]+[lines[dataindex]]+lines[dataindex:])+'\n')
reject('reordered-chunks','\n'.join(lines[:dataindex]+[lines[dataindex+1],lines[dataindex]]+lines[dataindex+2:])+'\n')
reject('checksum',positive.replace('checksum=','checksum=1',1))
reject('mixed-build',positive.replace('YIELD_DATA build=PERSIST_LOCAL','YIELD_DATA build=OTHER',1))
reject('mixed-run',re.sub(r'(?m)^(YIELD_CAPTURE build=\S+ run=)([0-9]+)',lambda m:m[1]+str(int(m[2])+1),positive,count=1))
reject('truncated',positive[:-1]);reject('NUL',positive+'\x00\n');reject('concatenated-run',positive+positive)
hle_index=next(i for i,l in enumerate(lines) if l.startswith('HLE_STATE '))
reject('missing-legacy-hle','\n'.join(lines[:hle_index]+lines[hle_index+1:])+'\n')
reject('missing-stall-end','\n'.join(l for l in lines if not l.startswith('STALL_END '))+'\n')
reject('stall-io-failed',positive.replace('io_ok=1','io_ok=0'))
def semantic(name,index,change):
 copy=lines.copy();copy[index]=change(copy[index]);trailer=next(i for i in range(index,len(copy)) if copy[i].startswith('YIELD_END '));start=max(i for i in range(index+1) if copy[i].startswith('YIELD_CAPTURE '))
 copy[trailer]=re.sub(r'checksum=[0-9]+','checksum='+str(checksum(copy[start:trailer])),copy[trailer]);reject(name,'\n'.join(copy)+'\n')
idx=next(i for i in range(dataindex,end) if 'hle_probe_epoch=' in lines[i]);semantic('epoch-mismatch',idx,lambda l:re.sub(r'hle_probe_epoch=\d+','hle_probe_epoch=99',l))
idx=next(i for i,l in enumerate(lines) if l.startswith('YIELD_DATA ') and 'yp_lifetime=0' in l);semantic('unknown-stale-payload',idx,lambda l:l.replace('yp_lifetime=0','yp_lifetime=1'))
semantic('wrong-reader-status',capture,lambda l:l.replace('status=1','status=2'))
semantic('wrong-schema',capture,lambda l:l.replace('schema=1','schema=9'))
semantic('wrong-capture-interval',capture,lambda l:re.sub(r'tick_end=\d+','tick_end=999999',l))
# Existing backend failure and lock contention, not just edited text.
import os
for name,extra in [('sink-fails-first',{'PERSIST_FAIL_AT':'1'}),('sink-fails-data',{'PERSIST_FAIL_AT':'3'}),('sink-lock-busy',{'PERSIST_LOCKED':'1'})]:
 data=run(['qemu-aarch64-static','-cpu','max',binary,'3'],name,dict(os.environ,**extra));reject(name,data.decode())
# CLI separates complete observability, unavailable, and malformed captures.
for filename,code in [('valid-only.txt',0),('mode3.txt',2),('missing-data.partial',1)]:
 cmd=['python3',str(root/'scripts/check_yield_stall_log.py'),str(out/filename),'--build-id','PERSIST_LOCAL']
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
 (out/(filename+'-cli.txt')).write_bytes(r.stdout);commands.append({'command':cmd,'exit':r.returncode,'expected_exit':code});assert r.returncode==code
# Legacy modes remain consumable with macros off.
run(['python3',root/'runtime/switch/test/test_stall_observer.py','--out',out/'legacy'],'legacy-controls')
run(['python3',root/'runtime/switch/test/test_stall_observer.py','--hle-observer','--out',out/'legacy-hle'],'legacy-hle-controls')
inputs=[src/'lift_nro_io.c',src/'lift_yield_persist.h',src/'lift_yield_probe.h',src/'lift_yield_probe_impl.h',src/'lift_dispatch.c',src/'lift_hle_observer.h',src/'lift_hle_observer_impl.h',src/'lift_threads.c',src/'lift_pm4_queue.c',root/'runtime/switch/test/test_pm4_yield_probe.c',root/'scripts/check_pm4_yield_probe.py',root/'scripts/check_yield_stall_log.py',root/'scripts/check_stall_pair.py',root/'scripts/check_hle_stall_pair.py',root/'scripts/check_combined_game_log.py',Path(__file__).resolve()]
manifest={'status':'PASS','synthetic':True,'classifications':sorted(classifications),'reports':reports,'negatives':cases,'commands':commands,'inputs':{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}}
manifest['outputs']={str(f.relative_to(out)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.rglob('*')) if f.is_file()}
(out/'results.json').write_text(json.dumps(manifest,indent=2)+'\n');print('YIELD_STALL_PERSISTENCE_LOCAL_PASS modes=10 negatives='+str(len(cases)))
