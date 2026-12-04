"""Combined preparatory ARM64 producer->IO->native reader->HUD text->closure bank.
CP hooks and eight CP stream closures are doubles: never a global PASS.
"""
import subprocess,json,hashlib,importlib.util,os
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3308/partial-bank';O.mkdir(exist_ok=True,parents=True);B=Path('/tmp/me1-build/t3308-bank');B.mkdir(exist_ok=True,parents=True);G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','e2/t3308-joint-bank'],text=True).strip()
def blob(p):return subprocess.check_output(G+['show',c+':'+p]).decode()
paths=['runtime/switch/source/'+n for n in ['lift_capture_context.c','lift_capture_context.h','lift_off_bench.c','lift_off_bench.h','lift_capture_exit.c','lift_capture_exit.h','lift_session.h','lift_autobench.c','lift_autobench.h','lift_calibration.c','lift_calibration.h','lift_overlay.c']]+['tests/t3304/bank.c','tests/t3015/point_base.c']
for p in paths:(B/Path(p).name).write_text(blob(p))
fixture=blob('tests/t3304/bank.c');fixture='#define main unused_calibration_main\n#include "point_base.c"\n#undef main\n'+fixture
fixture=fixture.replace('int lift_scene_observe(unsigned a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){return 1;}', '''int lift_scene_observe(unsigned a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){fixture();LiftCalPoint p=point();char text[256],path[512];lift_cal_point_status_json(text,sizeof text,&p);lift_session_path(path,sizeof path,"point.json");FILE*f=fopen(path,"w");assert(f);fputs(text,f);fclose(f);return p.found==63;}''')
fixture=fixture.replace(' lift_capture_mark_commit();lift_capture_mark_commit();',' lift_capture_mark_commit();lift_capture_mark_commit();assert(lift_capture_image_arm(1));')
fixture=fixture.replace(' streams();finished=1;', ''' lift_capture_image_ready();uint64_t mark=0;assert(lift_capture_image_claim(&mark));unsigned char pixels[8]={10,20,30,255,255,255,255,255};assert(lift_capture_image_save(pixels,2,1,1,mark,132000000000ull,42));
 streams();finished=1;''')
fixture=fixture.replace('int main(int argc,char **argv){','extern void bank_hud(const char*);\nint main(int argc,char **argv){')
fixture=fixture.replace(' lift_off_bench_poll(100999);',' bank_hud("progress");lift_off_bench_poll(100999);')
fixture=fixture.replace('lift_capture_exit_presented(132000);','bank_hud("closed");lift_capture_exit_presented(132000);')
(B/'fixture.c').write_text(fixture)
overlay=blob('runtime/switch/source/lift_overlay.c');a=overlay.index('extern int lift_off_bench_active(void)');b=overlay.index('static int config_error(',a)
hud='#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n#include "lift_capture_exit.h"\nextern const char* lift_r0v3_status_text(void) __attribute__((weak));\n'+overlay[a:b]+'''\nvoid bank_hud(const char* name){char text[512]={0};autobench_append(text,sizeof text,132000000000ull);char path[512];extern int lift_session_path(char*,size_t,const char*);snprintf(path,sizeof path,"hud-%s.txt",name);char dest[512];lift_session_path(dest,sizeof dest,path);FILE*f=fopen(dest,"w");if(f){fputs(text,f);fclose(f);}}\n''';(B/'hud.c').write_text(hud)
units=['fixture.c','hud.c','lift_capture_context.c','lift_off_bench.c','lift_autobench.c','lift_capture_exit.c','lift_calibration.c'];cmd=['aarch64-linux-gnu-gcc','-std=c11','-D_POSIX_C_SOURCE=200809L','-O2','-I'+str(B),*[str(B/u)for u in units],'-o',str(B/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),'ok'],env=dict(os.environ,BANK_OUT=str(O)),capture_output=True,text=True);(O/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
s=importlib.util.spec_from_file_location('context',W/'scripts/t3308/context_read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);context=m.read(O);assert context['scene_snapshot_valid']and context['image_payload_valid']and not context['global_complete']
assert 'Guardada'in(O/'hud-closed.txt').read_text();(O/'context-result.json').write_text(json.dumps(context,indent=2))
r=dict(status='PARTIAL_BANK_ONLY',global_pass=False,commit=c,sources={p:hashlib.sha256(blob(p).encode()).hexdigest()for p in paths},command=cmd,real=['coordinator/root reservation/OFF timer','calibration point/status producer','tracked image/receipt IO and payload checksum','native context reader','shared overlay autobench text and closure acknowledgement logic'],doubles=['CP transition/status/cancel/drained callbacks','eight CP stream closures via tmpfile, NOT actual CP writers','scene guest memory synthetic point fixture','pixel buffer/GPU copy and timestamps injected','HUD facade text extraction; no rasterizer/final image inspection in this bank','launcher acknowledgement callback simulated'],missing=['real CP producers/hooks and phase ledger','T3305 shared system-tick endpoint producer bindings','native scene/image phase-cut identity adapters','full reader verdict fed into runtime HUD','rasterized final HUD inspection','final source recompilation/selection'],nro_linked=False,physical=False)
(O/'result.json').write_text(json.dumps(r,indent=2));print('PARTIAL bank: real coordinator/calibration/image IO/native reader/HUD text/close; CP hooks and SDK mocked; global_pass=false')
