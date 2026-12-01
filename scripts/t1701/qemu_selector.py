from pathlib import Path
import subprocess,json
r=Path('/mnt/v/masseffect/me1-sw2');w=r/'out/cached-upload-on133';o=r/'out/135-cached-upload-prepared';t=Path('/tmp/me1-build/t1701/qemu-selector');t.mkdir(parents=True,exist_ok=True)
(t/'switch.h').write_text("""
#include <stdint.h>
typedef uint64_t u64;typedef struct {uint64_t held,down;} PadState;
#define HidNpadButton_Left 1
#define HidNpadButton_Right 2
#define HidNpadButton_A 4
void consoleInit(void*);void consoleUpdate(void*);void consoleExit(void*);
int appletMainLoop(void);void padUpdate(PadState*);u64 padGetButtonsDown(PadState*);u64 padGetButtons(PadState*);void svcSleepThread(int64_t);void padInitializeAny(PadState*);
""")
s=(w/'runtime-ui-source/runtime_lift.c').read_text();block=s[s.index('    padInitializeAny(&pad);'):s.index('    mark("LIFT_PAD_OK");')]
fixture=r"""
#include <switch.h>
#include "telemetry-contract.h"
#include <assert.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
static unsigned scenario,step,calls,configured,order,init_order,config_order,exit_order;
static PadState *active;
static const unsigned off[]={0,4,4,0,0};
static const unsigned on[]={0,2,0,4,4,0,0};
static const unsigned retry[]={0,4,0,4,4,0,0};
void consoleInit(void*p){}void consoleUpdate(void*p){}void consoleExit(void*p){exit_order=++order;}
int appletMainLoop(void){return scenario==3?0:step<25;}
void padInitializeAny(PadState*p){p->held=p->down=0;active=p;}
void padUpdate(PadState*p){const unsigned*a=scenario==1?on:scenario==2?retry:off;unsigned n=scenario==1||scenario==2?7:5;unsigned v=step<n?a[step]:0;step++;p->down=v&~p->held;p->held=v;}
u64 padGetButtonsDown(PadState*p){return p->down;}u64 padGetButtons(PadState*p){return p->held;}void svcSleepThread(int64_t n){}
int me1_cached_configure(unsigned v){calls++;assert(!init_order);if(scenario==2&&calls==1)return 0;assert(v==(scenario==1));configured=1;config_order=++order;return 1;}
int me1_cached_snapshot(Me1CachedTelemetry*p){return 0;}
void lift_overlay_log(const char*s,...){assert(configured);}
static void mark(const char*s){}
static int boot(void){PadState pad;BLOCK
 assert(configured && !padGetButtons(&pad));init_order=++order;assert(config_order<exit_order&&exit_order<init_order);return 1;}
int main(int argc,char**argv){scenario=argc>1?atoi(argv[1]):0;char b[128];me1_cached_ui_choice_line(b,sizeof b);assert(strstr(b,"OFF"));int ok=boot();if(scenario==3){assert(!ok&&!configured&&!init_order);return 0;}assert(ok);assert(!me1_cached_ui_select(0)&&!me1_cached_ui_select(1));assert(me1_cached_ui_freeze());assert(calls==(scenario==2?2:1));puts("PASS selector configure freeze drain initialize order");}
""".replace('BLOCK',block).replace('#include <stdlib.h>','#include <stdlib.h>\n#include <string.h>')
(t/'test.c').write_text(fixture)
c=['aarch64-linux-gnu-gcc','-static','-std=c11','-D__SWITCH__','-I'+str(t),'-I'+str(w/'runtime-ui-source'),str(w/'runtime-ui-source/cached_ui.c'),str(t/'test.c'),'-o',str(t/'test')];a=subprocess.run(c,capture_output=True,text=True);assert a.returncode==0,a.stderr
results=[]
for m in range(4):
 a=subprocess.run(['qemu-aarch64-static',str(t/'test'),str(m)],capture_output=True,text=True);(o/('qemu-selector-'+str(m)+'.log')).write_text(a.stdout+a.stderr);assert a.returncode==0,a.stdout+a.stderr
 if m==2:assert 'ERROR: cached configure rejected' in a.stdout
 results.append({'mode':m,'status':'PASS'})
(o/'qemu-selector.json').write_text(json.dumps({'status':'PASS','results':results,'scope':'AArch64 QEMU: actual Switch selector and runtime boot boundary with mocked controller and renderer; no Horizon GPU execution'},indent=2));print(results)
