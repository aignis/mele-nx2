from pathlib import Path
import shutil
import json,subprocess,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
h=r/'out/t65/pc-headers';h.mkdir(parents=True,exist_ok=True)
for n in ['t633_resolution_measure.h','t8_hud_measurements.h','t8_fps_hud.h','t521_vkpc_save.h','t8_cache_io.h']:
 src=r/'renderer/switch_videocore/include'/n
 if src.exists():shutil.copyfile(src,h/n)
base=Path('/home/icasula/e1-t427-pc-bank/t529/after');jobs=json.loads((base/'commands.json').read_text());mapping={};commands=[]
cwd='/home/icasula/e3-t5-f952-20261123/build'
for index,name,rel in [(0,'rasterizer.cpp','renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_rasterizer.cpp'),(11,'backend.cpp','renderer/switch_videocore/abi/backend.cpp')]:
 cmd=list(jobs[index]);old=cmd[cmd.index('-o')+1];mapping[old]=str(out/(name+'.o'))
 cmd[1:1]=['-DLIFT_GFX=1','-I'+str(r/'out/t65/pc-headers'),'-MD','-MF',str(out/(name+'.d'))]
 src=r/rel
 if name=='backend.cpp':
  src=out/name;src.write_text('extern "C" void t65_verify_hud(); extern "C" void lift_t633_sample();\n'+(r/rel).read_text().replace('   T633::Flush();','   T633::Flush();\n   t65_verify_hud(); lift_t633_sample();'))
 if len(sys.argv)>2 and sys.argv[2]=='control':
  src=out/name;src.write_bytes(subprocess.check_output(['git','show','35e00341:'+rel],cwd=r))
 cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=mapping[old]
 with (out/(name+'.log')).open('w') as log:p=subprocess.run(cmd,cwd=cwd,stdout=log,stderr=log)
 commands.append(cmd);(out/'commands.json').write_text(json.dumps(commands,indent=2));print(name,p.returncode,flush=True);p.check_returncode()
stub=out/'counter.cpp';stub.write_text(r'''#include <cstdlib>
#include <cstdio>
#include <cassert>
#include <cstring>
extern "C" {
unsigned long long t633_test_work_count;
}
#include "/home/icasula/e3-t65-async-resolution/out/t65/pc-headers/t8_hud_measurements.h"
extern "C" void t65_verify_hud(){
 T8HudMeasurements s; assert(t8_hud_measurements_snapshot(&s));
 assert(s.valid&T8HudScene);assert(s.scene_origin==3);assert(s.draw_ordinal);
 char text[1024];T8::HudMeasurements::Format(text,sizeof text,s,1920,1080);
 assert(std::strstr(text,"pase sin clasificar"));
 FILE* f=std::fopen("hud-proof.txt","w");assert(f);std::fputs(text,f);std::fclose(f);
}
extern "C" {
void t537_work(int){++t633_test_work_count;}
int lift_diag_enabled(){return 0;}
int lift_session_reserve(const char*,const char*,unsigned long long,unsigned long long);
int lift_session_attach_path(const char*);
const char* lift_session_directory();
}
__attribute__((constructor)) static void start(){
 const char* root=std::getenv("T672_RUN_ROOT");assert(root);
 assert(lift_session_reserve(root,"00000000000000000000000000000672",1,2));
 char path[512];std::snprintf(path,sizeof path,"%s/t8-telemetry.log",lift_session_directory());
 assert(lift_session_attach_path(path));assert(!lift_diag_enabled());
 // Emulate tee_write's g_diag_on=0 discard at the process descriptor, too.
 assert(std::freopen("/dev/null","w",stdout));
}
''')
subprocess.run(['/usr/bin/clang++-19','-DLIFT_GFX=1','-c',str(stub),'-o',str(out/'counter.o')],check=True)
subprocess.run(['cc','-DLIFT_GFX=1','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(out/'session.o')],check=True)
link=[mapping.get(x,x) for x in jobs[-1]];link.extend([str(out/'counter.o'),str(out/'session.o')]);link[link.index('-o')+1]=str(out/'replay')
with (out/'link.log').open('w') as log:p=subprocess.run(link,cwd=cwd,stdout=log,stderr=log)
commands.append(link);(out/'commands.json').write_text(json.dumps(commands,indent=2));p.check_returncode();print('PASS link',flush=True)
