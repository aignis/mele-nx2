import pathlib,subprocess,json,re
W=pathlib.Path(__file__).resolve().parents[2];O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t3602/tests');O.mkdir(parents=True,exist_ok=True);B=pathlib.Path('/tmp/me1-build/t3602/tests');B.mkdir(parents=True,exist_ok=True)
src=(W/'renderer/base133/layers/01/backend.cpp').read_text();provider=src[src.index('extern "C" int lift_vc_presentation_snapshot'):src.index('extern "C" void lift_vc_note_fast_invalidation')]
test='#include "t8_frame_profile.h"\n#include <cassert>\n'+provider+'''int main(){
 LiftVcPresentationSnapshot s{sizeof(s),1};assert(!lift_vc_presentation_snapshot(nullptr));assert(!lift_vc_presentation_snapshot(&s));
 LiftVcProfile p{};p.frames=1;p.F_ns=123;
 assert(T8::Profile::snapshots.PublishOutcome(p,2,1,1,1,1,false,true,1));
 assert(lift_vc_presentation_snapshot(&s));assert(s.completed==1&&s.images==1&&!s.blanks&&!s.failed&&s.host_sequence==1&&s.profile.frames==1);
 assert(!T8::Profile::snapshots.PublishOutcome(p,2,1,1,1,1,false,true,1));
 assert(T8::Profile::snapshots.PublishOutcome({},2,2,2,1,2,false,false,1));
 assert(lift_vc_presentation_snapshot(&s)&&s.failed==1&&s.completed==1&&s.last_sequence==2);
 s.version=2;assert(!lift_vc_presentation_snapshot(&s));s.version=1;s.size=0;assert(!lift_vc_presentation_snapshot(&s));
 puts("PASS existing real provider: size/version guards, coherent image/failure outcomes, duplicate rejection");}
'''
(B/'provider.cpp').write_text(test)
p=subprocess.run(['g++','-std=c++23','-pthread','-I'+str(W/'renderer/base133/layers/01'),str(B/'provider.cpp'),'-o',str(B/'provider')],capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'provider')],capture_output=True,text=True);(O/'provider.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
# The test-only access transformation changes access, never field order or types.
header=(W/'renderer/base133/layers/01/t8_frame_profile.h').read_text();(B/'layout.h').write_text(header.replace('class Snapshots {','struct Snapshots {'))
layout='#include "layout.h"\n#include <cstddef>\nextern "C" {\n'+''.join('char layout_'+name+'['+expr+'];\n' for name,expr in [('size','sizeof(T8::Profile::Snapshots)'),('total','offsetof(T8::Profile::Snapshots,total)+1'),('publication','offsetof(T8::Profile::Snapshots,publication)+1'),('presentation','offsetof(T8::Profile::Snapshots,presentation)+1'),('error','offsetof(T8::Profile::Snapshots,error)+1'),('shutdown','offsetof(T8::Profile::Snapshots,shutdown)+1')])+'}\n'
(B/'layout.cpp').write_text(layout)
rec=json.loads(pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t3602/objects/backend.cpp.o.receipt.json').read_text());cmd=rec['command'].copy();cmd[cmd.index('-c')+1]=str(B/'layout.cpp');cmd[cmd.index('-o')+1]=str(B/'layout.o');cmd[cmd.index('-MF')+1]=str(B/'layout.d')
p=subprocess.run(cmd,capture_output=True,text=True);(O/'layout-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-S',str(B/'layout.o')],text=True);(O/'layout.nm').write_text(nm);values={m[2]:int(m[1],16)-(m[2]!='size') for line in nm.splitlines()if(m:=re.search(r'^[0-9a-f]+ ([0-9a-f]+) [A-Za-z] layout_(\w+)$',line))}
assert values['size']==0x480
(O/'result.json').write_text(json.dumps(dict(status='PASS',layout=values,provider=p.returncode==0,provider_source='exact function extracted from selected backend source; native CPU test only',layout_transformation='class Snapshots -> struct Snapshots, access only; production objects unchanged'),indent=2));print('PASS provider and Switch layout',values)
