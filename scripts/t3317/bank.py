"""Real coordinator/OFF/closure with controlled CP hooks; production HUD body and rasterizer.
Synthetic clock and CP completion, no physical or comparability claim.
"""
from pathlib import Path
import subprocess,json,hashlib,struct,zlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3317';B=Path('/tmp/me1-build/t3317-bank');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','entrega/3317-phase-hud'],text=True).strip()
def blob(ref,p):return subprocess.check_output(G+['show',ref+':'+p]).decode('utf-8-sig')
def function(s,name):
 a=s.index(name);a=s.rfind('\n',0,a)+1;b=s.index('{',a);i=b+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
source=blob(c,'runtime/switch/source/lift_overlay.c')
facade=blob('019bf319','scripts/t3237/hud_facade.cpp').replace('extern "C" {','extern "C" {\n#include "lift_capture_context.h"\n#include "lift_capture_exit.h"\n#include "lift_off_bench.h"\nunsigned bank_mode(void);').replace('return 1;}','return bank_mode();}')
a=source.index('/* T3260:');b=source.index('static int config_error(',a)
facade+=function(source,'int lift_overlay_capture_lines(')+source[a:b]+function(source,'void lift_overlay_get_hud_lines(')+'\n}\n';(B/'facade.cpp').write_text(facade)
fixture=blob(c,'tests/t3304/bank.c').replace('int main(int argc,char **argv){','extern void bank_draw(const char*,uint64_t);\nint main(int argc,char **argv){')
fixture=fixture.replace('lift_off_bench_poll(100999);','lift_off_bench_poll(100999);bank_draw("off",100999);')
fixture=fixture.replace('lift_off_bench_poll(101000);assert','lift_off_bench_poll(101000);bank_draw("transition",101000);assert')
fixture=fixture.replace('assert(requests==1&&lift_capture_joint_streams_begin());','assert(requests==1&&lift_capture_joint_streams_begin());bank_draw("joint",101002);')
fixture=fixture.replace('assert(lift_capture_phase()==LIFT_CAPTURE_DRAIN);','assert(lift_capture_phase()==LIFT_CAPTURE_DRAIN);bank_draw("drain",101003);')
fixture=fixture.replace('assert(lift_capture_phase()==LIFT_CAPTURE_FAILED);','assert(lift_capture_phase()==LIFT_CAPTURE_FAILED);bank_draw("failure",111003);')
fixture=fixture.replace('assert(lift_capture_exit_closed());','assert(lift_capture_exit_closed());bank_draw("result",132000);')
(B/'fixture.c').write_text(fixture)
(B/'visual.cpp').write_text(r"""
#define VK_NO_PROTOTYPES
#include "t8_fps_hud.h"
#include "lift_capture_exit.h"
#include <cassert>
#include <vector>
extern "C" {
static uint64_t now;
static unsigned mode;
unsigned bank_mode(){return mode;}
unsigned bank_open(){return 0;}
uint64_t bank_visual_now_ns(){return now;}
const char* lift_r0v3_status_text(){return "Marcar tramo [A]";}
const char* lift_scene_status_text(){return "";}
unsigned lift_overlay_is_open(){return 0;}
unsigned lift_overlay_revision(){static unsigned r;return ++r;}
int t8_diag_get_breakdown(T8DiagBreakdown*p){*p={};return 1;}
void bank_draw(const char* label,uint64_t ms){
 now=ms*1000000;T8::FpsHud::State hud;std::vector<uint8_t> pixels(T8::FpsHud::kStagingBytes);
 assert(hud.UpdateAndRasterize(now,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data()));
 assert(!strstr(hud.text,"[A]")&&!strstr(hud.text,"Menu rapido"));
 assert(!strstr(hud.text,"comparable"));
 auto r=hud.cached_rect;assert(r.w&&r.h);std::vector<unsigned char> frame(1280*720*3,35);
 for(unsigned y=0;y<r.h;++y)for(unsigned x=0;x<r.w;++x)for(unsigned ch=0;ch<3;++ch)frame[((y+r.y)*1280+x+r.x)*3+ch]=pixels[(y*r.w+x)*4+ch];
 char path[80];snprintf(path,sizeof path,"%s.ppm",label);FILE*f=fopen(path,"wb");assert(f);fprintf(f,"P6\n1280 720\n255\n");assert(fwrite(frame.data(),1,frame.size(),f)==frame.size());assert(!fclose(f));
 hud.Presented(now);printf("DRAW %s menu=0 mode=0 %s\n",label,hud.text);
}
}
""")
inc=['-I'+str(W/'runtime/switch/source'),'-I'+str(W/'renderer/base133/layers/01')];objects=[]
for src in [B/'fixture.c',B/'facade.cpp',B/'visual.cpp']+[W/'runtime/switch/source'/(n+'.c')for n in ['lift_capture_context','lift_off_bench','lift_autobench','lift_capture_exit']]:
 obj=B/(src.stem+'.o');cpp=src.suffix=='.cpp';cmd=['g++' if cpp else 'gcc','-std=c++20' if cpp else '-std=c11','-D_POSIX_C_SOURCE=200809L','-ffunction-sections','-fdata-sections',*inc,'-c',str(src),'-o',str(obj)];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr;objects.append(str(obj))
subprocess.run(['g++','-Wl,--gc-sections',*objects,'-o',str(B/'bank')],check=True)
images=[]
for case in ['ok','drain-timeout']:
 d=O/case;d.mkdir(exist_ok=True);import os
 p=subprocess.run([str(B/'bank'),case],env=dict(os.environ,BANK_OUT=str(d)),cwd=d,capture_output=True,text=True);(d/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for ppm in d.glob('*.ppm'):
  raw=ppm.read_bytes().split(b'\n',3)[3];scan=b''.join(b'\0'+raw[y*3840:(y+1)*3840]for y in range(720))
  def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
  png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
  target=R/'out/png'/('t3317-'+c[:12]+'-'+case+'-'+ppm.stem+'.png');target.write_bytes(png);images.append(dict(path=str(target),sha256=hashlib.sha256(png).hexdigest()))
(O/'bank.json').write_text(json.dumps(dict(commit=c,images=images,scope=__doc__,runtime_sources=['lift_capture_context','lift_off_bench','lift_autobench','lift_capture_exit']),indent=2));print('PASS real coordinator -> production HUD body -> rasterizer, closed menu and hidden monitor, all phases/result/failure')
