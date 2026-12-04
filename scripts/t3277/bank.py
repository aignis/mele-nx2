"""T3256 timer/IO fixture + production overlay body + T3237 rasterizer path.
Synthetic clock, telemetry, scene and launcher. No NRO or physical execution.
"""
from pathlib import Path
import subprocess,json,hashlib,struct,zlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3277';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3277');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
commit=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3277-off-capture-hud'],text=True).strip()
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p]).decode('utf-8-sig')
def function(s,name):
 a=s.index(name);a=s.rfind('\n',0,a)+1;b=s.index('{',a);i=b+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
source=blob(commit,'runtime/switch/source/lift_overlay.c');assert source== (W/'runtime/switch/source/lift_overlay.c').read_text(encoding='utf-8-sig')
full_commands=[]
for compiler,flags,label in [('gcc',[],'native'),('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc',['-D__SWITCH__','-march=armv8-a','-I/opt/devkitpro/libnx/include'],'switch')]:
 cmd=[compiler,'-std=gnu11',*flags,'-I'+str(W/'runtime/switch/source'),'-c',str(W/'runtime/switch/source/lift_overlay.c'),'-o',str(B/('full-overlay-'+label+'.o'))]
 full_commands.append(cmd);p=subprocess.run(cmd,capture_output=True,text=True);(O/('full-overlay-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
a=source.index('/* T3260:');b=source.index('static int config_error(',a)
facade=blob('019bf319','scripts/t3237/hud_facade.cpp');facade=facade.replace('static unsigned g_open,','static unsigned g_open,');facade=facade.replace('return 1;}','return bank_mode();}')
facade=facade.replace('extern "C" {','extern "C" {\nunsigned bank_mode();\n#include "lift_capture_exit.h"')
facade+=source[a:b]+function(source,'void lift_overlay_get_hud_lines(')+'\n}\n';(B/'facade.cpp').write_text(facade)
fixture=blob(commit,'scripts/t3261/fixture.c')
fixture=fixture.replace('static unsigned elapsed,finalized;','static unsigned elapsed,finalized;\nuint64_t bank_clock_ms;\nvoid bank_draw(const char*,unsigned);')
fixture=fixture.replace('  lift_off_bench_poll(100000+elapsed);','  bank_clock_ms=100000+elapsed;lift_off_bench_poll(bank_clock_ms);\n  if(elapsed==99000)bank_draw("progress",1);\n  if(elapsed==100000)bank_draw("saving",1);')
fixture=fixture.replace(' lift_capture_exit_presented_revision(200000,revision);',' bank_clock_ms=200000;bank_draw(fail?"failure":"saved",1);bank_draw(fail?"failure-hidden":"saved-hidden",0);')

fixture=fixture.replace('#include "lift_session.h"','#include "lift_session.h"\n#include "lift_overlay.h"\n#include <stdarg.h>')
fixture=fixture.replace('static unsigned elapsed,finalized;', """static LiftOverlay bank_menu;static int allow_prepare;static unsigned prepares,commits,present_marks;
unsigned bank_menu_open(void){return bank_menu.open;}
int lift_capture_mark_prepare(unsigned m,uint64_t now){(void)m;(void)now;++prepares;return allow_prepare;}
void lift_capture_mark_commit(void){++commits;}
void lift_vc_present_mark(void){++present_marks;}
void lift_overlay_log(const char*fmt,...){char line[256];va_list ap;va_start(ap,fmt);vsnprintf(line,sizeof line,fmt,ap);va_end(ap);lift_session_log_line(line);}
static void press(unsigned b,uint64_t now){unsigned old=bank_menu.marker;lift_overlay_input(&bank_menu,b,now);lift_overlay_commit_mark(&bank_menu,old,now);}
static unsigned elapsed,finalized;""")
a=fixture.index(' lift_session_log_line("OVERLAY MARK');b=fixture.index(' for(elapsed=0;',a)
fixture=fixture[:a]+""" extern const char* lift_r0v3_status_text(void);assert(strstr(lift_r0v3_status_text(),"[A]"));
 lift_overlay_init(&bank_menu);bank_menu.open=1;bank_menu.selected=3;
 press(OVERLAY_A,99000000000ull);assert(bank_menu.open&&bank_menu.marker==0&&!lift_off_bench_active());
 allow_prepare=1;press(0,100000000000ull);press(OVERLAY_A,100000000000ull);
 assert(bank_menu.marker==1&&!bank_menu.open&&bank_menu.capture_until_release&&lift_off_bench_active());
 assert(prepares==2&&commits==1&&present_marks==1);
 uint64_t buttons=OVERLAY_A;int32_t x=1,y=1,u=1,v=1;lift_overlay_filter_pad(&bank_menu,&buttons,&x,&y,&u,&v);assert(!buttons&&!x&&!y&&!u&&!v);
 press(OVERLAY_A,100100000000ull);assert(bank_menu.marker==1); /* held button */
"""+fixture[b:]
fixture=fixture.replace('  bank_clock_ms=100000+elapsed;', """  if(elapsed==20000 || elapsed==75000){bank_menu.open=1;press(0,(100000ull+elapsed)*1000000);press(OVERLAY_A,(100000ull+elapsed)*1000000);assert(!bank_menu.open&&bank_menu.marker==1&&prepares==2&&commits==1&&present_marks==1);}
  bank_clock_ms=100000+elapsed;""")
fixture=fixture.replace(' assert(finalized==1);',' assert(prepares==2&&commits==1&&present_marks==1);puts("PASS one accepted MARK, menu auto-close, held A, repeated A at 20/75 seconds, original 100s deadline");\n assert(finalized==1);')

(B/'fixture.c').write_text(fixture)
for name in ['lift_autobench.c','lift_autobench.h','lift_off_bench.c','lift_off_bench.h','lift_session.c','lift_session.h','lift_capture_exit.c','lift_capture_exit.h']:
 (B/name).write_text(blob(commit,'runtime/switch/source/'+name))
visual=r'''
#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include "lift_capture_exit.h"
#include <cassert>
#include <vector>
extern "C" {
static unsigned mode=1;
unsigned bank_mode(){return mode;}
unsigned bank_menu_open();
unsigned bank_open(){return bank_menu_open();}
extern uint64_t bank_clock_ms;
uint64_t bank_visual_now_ns(){return bank_clock_ms*1000000ull;}
const char* lift_r0v3_status_text(){return "";}
const char* lift_scene_status_text(){return "";}
unsigned lift_overlay_is_open(){return 0;}
unsigned lift_overlay_revision(){static unsigned r;return ++r;}
int t8_diag_get_breakdown(T8DiagBreakdown*p){*p={};return 1;}
void bank_draw(const char* label,unsigned m){
 mode=m;T8::FpsHud::State hud;std::vector<uint8_t> pixels(T8::FpsHud::kStagingBytes);
 assert(hud.UpdateAndRasterize(bank_visual_now_ns(),{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));
 assert(!bank_open());assert(!strstr(hud.text,"[A]"));assert(!strstr(hud.text,"Marcar tramo"));if(!strcmp(label,"progress"))assert(strstr(hud.text,"Captura en curso 99/100 s"));assert(!strstr(hud.text,"Menu rapido"));
 auto r=hud.cached_rect;assert(r.w&&r.h);std::vector<unsigned char> frame(1280*720*3,35);
 for(unsigned y=0;y<r.h;++y)for(unsigned x=0;x<r.w;++x)for(unsigned c=0;c<3;++c)frame[((y+r.y)*1280+x+r.x)*3+c]=pixels[(y*r.w+x)*4+c];
 char path[80];snprintf(path,sizeof path,"%s.ppm",label);FILE*f=fopen(path,"wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");assert(fwrite(frame.data(),1,frame.size(),f)==frame.size());assert(!fclose(f));
 hud.Presented(bank_visual_now_ns());
 printf("DRAW %s menu=0 mode=%u text=%s\n",label,m,hud.text);
}
}
'''

import ast
module=ast.parse(blob('36973cad','scripts/t3276/test.py'));prefix=next(ast.literal_eval(n.value)for n in module.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='prefix'for t in n.targets))
selection=json.loads((R/'out/t3264/link-selection.json').read_text());selected=next(x for x in selection['objects']if x['member']=='r0v3_capture.o');rec=json.loads(Path(selected['receipt']).read_text());sr=next(x for x in rec['sources']if x['git_path'].endswith('capture.cpp'));status=function(blob(sr['commit'],sr['git_path']),'extern "C" const char* lift_r0v3_status_text()')
visual=visual.replace('#define VK_NO_PROTOTYPES','#include <atomic>\n#define VK_NO_PROTOTYPES').replace('const char* lift_r0v3_status_text(){return "";}',prefix+status)

(B/'visual.cpp').write_text(visual)
inc=['-I'+str(W/'runtime/switch/profiler'),'-I'+str(B),'-I'+str(W/'runtime/switch/source'),'-I'+str(W/'renderer/base133/layers/01')]
objects=[];commands=[]
for src in [B/'fixture.c',B/'lift_autobench.c',B/'lift_capture_exit.c',B/'lift_off_bench.c',B/'lift_session.c',B/'facade.cpp',B/'visual.cpp',W/'runtime/switch/source/lift_overlay.c']:
 obj=B/(src.stem+'.o');cpp=src.suffix=='.cpp';cmd=['g++' if cpp else 'gcc','-std=c++20' if cpp else '-std=c11','-D_POSIX_C_SOURCE=200809L','-DLIFT_OVERLAY_MARK_TEST','-ffunction-sections','-fdata-sections',*inc,'-c',str(src),'-o',str(obj)];commands.append(cmd);subprocess.run(cmd,check=True);objects.append(str(obj))
subprocess.run(['g++','-Wl,--gc-sections','-Wl,--wrap=fopen',*objects,'-o',str(B/'bank')],check=True)
images=[]
version=commit[:12]
for case in ['normal','fail']:
 d=O/(version+'-'+case);d.mkdir(exist_ok=True);p=subprocess.run([str(B/'bank'),case],cwd=d,capture_output=True,text=True);(d/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for phase in ['progress','saving','failure' if case=='fail' else 'saved','failure-hidden' if case=='fail' else 'saved-hidden']:
  raw=(d/(phase+'.ppm')).read_bytes().split(b'\n',3)[3];scan=b''.join(b'\0'+raw[y*3840:(y+1)*3840]for y in range(720))
  def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
  png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
  target=R/'out/png'/('t3277-'+version+'-'+case+'-'+phase+'.png');target.write_bytes(png);images.append(dict(path=str(target),sha256=hashlib.sha256(png).hexdigest()))
(O/'result.json').write_text(json.dumps(dict(commit=commit,fixture='current scripts/t3261/fixture.c with shared overlay admission and exact selected CP idle text',images=images,commands=commands,full_overlay_commands=full_commands,limits=__doc__),indent=2))
print('PASS full overlay/native+Switch, one admitted mark, original timer, repeated input, exact CP prompt hidden, real writers, rasterized result and exit gates')


# Written timer evidence, independent of the drawn wording.
import importlib.util
spec=importlib.util.spec_from_file_location('off_reader',W/'scripts/t2677/extract.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
checks=[]
for case in ['normal','fail']:
 d=O/(version+'-'+case);log=(d/'bank.log').read_text();run=d/next(l[4:]for l in log.splitlines()if l.startswith('DIR='));events=[json.loads(l)for l in (run/'off-autobench.jsonl').read_text().splitlines()]if case=='normal'else []
 if case=='normal':assert len(events)==2 and events[0]['mark_ms']==100000 and events[1]['elapsed_ms']==100000
 r=reader.analyze(dict(run_dir=str(run),diagnostic='off'));assert r['eligible'],r['reasons'];assert all(w['seconds']==20 for w in r['windows'])
 checks.append(dict(case=case,run=str(run),reader_eligible=True,events=events))
result=json.loads((O/'result.json').read_text());result['timer_and_readers']=checks;result['cp_status_source']=sr;(O/'result.json').write_text(json.dumps(result,indent=2))
