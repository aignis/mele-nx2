"""Run with Python on a host with a C compiler; never builds or runs an NRO."""
from pathlib import Path
import argparse,json,subprocess,shutil

def run(out, hle_observer=False):
    root=Path(__file__).resolve().parents[3]
    text=(root/'runtime/switch/source/lift_nro_io.c').read_text()
    start=text.index('void lift_stall_observer_sample(')
    function=text[start:text.index('\n}\n#endif',start)+2]
    harness=r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
typedef uint32_t Handle; typedef uint32_t Result;
enum { InfoType_ThreadTickCount, TickCountInfo_Total, DIAG_SLOTS=64, PERF_WORKER_RECORDS=128 };
typedef struct { uint64_t flip,wall_ns,cpu_ticks; uint32_t cpu_rc; int32_t result; unsigned mark; } WorkerMark;
static uint64_t g_blocks[DIAG_SLOTS],g_last_block[DIAG_SLOTS],g_worker_marks_written=1;
static WorkerMark g_worker_marks[PERF_WORKER_RECORDS];
static unsigned char g_ring_lock;
static unsigned lift_hle_calls=101,lift_thread_switches=12;
static int fail_io,fail_cpu,nlines,debug_calls;
static char lines[64][640];
static uint64_t armGetSystemTick(void) {static uint64_t tick;return ++tick;}
static uint64_t armGetSystemTickFreq(void) {return 31250000;}
static Result svcGetInfo(uint64_t *ticks,unsigned type,Handle h,unsigned sub) {(void)type;(void)sub;assert(h==77);*ticks=1234;return fail_cpu?9:0;}
static void ring_unlock(void){__atomic_clear(&g_ring_lock,__ATOMIC_RELEASE);}
unsigned lift_review_submitflips(void){return 3;}
static int lift_early_mark(const char *line) {assert(nlines<64);assert(strlen(line)<sizeof lines[0]-1);strcpy(lines[nlines++],line);return !fail_io;}
static void svcOutputDebugString(const char *line,unsigned long n){(void)line;(void)n;debug_calls++;}
"""
    main=r"""
int main(int argc,char **argv) {
 assert(argc==2);const char *mode=argv[1];
 g_blocks[2]=91;g_last_block[2]=0xabc;g_worker_marks[0].flip=3;g_worker_marks[0].mark=3;
 if(!strcmp(mode,"busy"))g_ring_lock=1;
 if(!strcmp(mode,"io"))fail_io=1;
 if(!strcmp(mode,"cpu"))fail_cpu=1;
 lift_stall_observer_sample(!strcmp(mode,"nohandle")?0:77,"OBS");
 assert(nlines==3);assert(strstr(lines[1],"slot=1 blocks=91 last_indirect=0xabc"));
 if(!strcmp(mode,"busy")){assert(strstr(lines[0],"worker_valid=0 worker_busy=1"));assert(g_ring_lock==1);}
 else {assert(strstr(lines[0],"worker_valid=1 worker_busy=0"));assert(!g_ring_lock);}
 if(fail_io){assert(strstr(lines[2],"io_ok=0"));assert(debug_calls==1);}else assert(strstr(lines[2],"io_ok=1"));
 if(fail_cpu)assert(strstr(lines[0],"cpu_rc=0x9"));
 if(!strcmp(mode,"nohandle"))assert(strstr(lines[0],"cpu_rc=0xffffffff"));
 for(int i=0;i<2;i++)lift_stall_observer_sample(77,"OBS");
 assert(nlines==3);lift_stall_observer_sample(77,"OBS");assert(nlines==6);
 for(int i=0;i<9;i++)lift_stall_observer_sample(77,"OBS");assert(nlines==6);
 lift_stall_observer_sample(77,"OBS");assert(nlines==9);
 lift_hle_calls++;lift_stall_observer_sample(77,"OBS");assert(nlines==9);
 puts("PASS");return 0;
}
"""
    if hle_observer:
        harness = '#include "lift_hle_observer_impl.h"\n' + harness
        harness = harness.replace('lines[64][640]', 'lines[256][640]').replace('nlines<64', 'nlines<256')
        main = main.replace('g_blocks[2]=91;', 'lift_hle_observer_reset(-1); hle_published[1].generation=1; hle_published[1].value.identity=0xbeef; g_blocks[2]=91;')
        main = main.replace('nlines==3', 'nlines==52').replace('nlines==6', 'nlines==104').replace('nlines==9', 'nlines==156').replace('lines[2]', 'lines[51]')
        main = main.replace('assert(nlines==52);assert', 'assert(nlines==52); assert(strstr(lines[3],"slot=0 valid=0 busy=1 generation=0 lifetime=0 identity=0x0")); assert(strstr(lines[2],"slot=-1 valid=1 busy=0")); assert')
    out.mkdir(parents=True,exist_ok=True)
    source=out/'observer-harness.c';source.write_text(harness+function+main)
    binary=out/'observer-harness'
    native=shutil.which('cc')
    compiler=native or shutil.which('aarch64-linux-gnu-gcc')
    assert compiler,'C compiler unavailable'
    runner=[] if native else ['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu']
    command=[compiler,*(['-DLIFT_HLE_OBSERVER','-I'+str(root/'runtime/switch/source')] if hle_observer else []),'-std=c11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation',str(source),'-o',str(binary)]
    c=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'compile.txt').write_bytes(c.stdout)
    assert c.returncode==0,c.stdout.decode()
    results=[]
    for mode in ['normal','busy','io','cpu','nohandle']:
        v=subprocess.run([*runner,str(binary),mode],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5)
        results.append({'case':mode,'exit':v.returncode,'output':v.stdout.decode()});assert v.returncode==0,results[-1]
    (out/'results.json').write_text(json.dumps(results,indent=2));print('OBSERVER_CONTROLS_PASS 5/5')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--hle-observer',action='store_true');a=p.parse_args();run(a.out,a.hle_observer)
