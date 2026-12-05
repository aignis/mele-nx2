"""Exercise the real ledger endpoint; mocks supply host registry/context only."""
import subprocess,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3610';B=Path('/tmp/me1-build/t3610');S=B/'source';cc=B/'test.cpp'
S.mkdir(parents=True,exist_ok=True)
for gp,c in json.loads((O/'build.json').read_text())['pins'].items():
 p=S/gp;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',c+':'+gp]))
cc.write_text(r'''
#include "t3187_frame.cpp"
#include <cassert>
#include <cstring>
static bool mismatch=false;static unsigned rev=2;static bool change=false;
extern "C" uint64_t lift_capture_marker_tramo(){return 7;}
extern "C" uint64_t lift_capture_reserved_id(){return 99;}
extern "C" uint64_t lift_capture_reserved_generation(){return 8;}
extern "C" unsigned lift_capture_phase(){return LIFT_CAPTURE_JOINT;}
extern "C" unsigned lift_capture_phase_revision(){return change?rev++:rev;}
extern "C" int lift_threads_frame_all(LiftFrameThread*p,size_t){p[0]={};p[0].handle=p[0].tid=syscall(SYS_gettid)+(mismatch?1:0);p[0].generation=123;return 1;}
int main(){LiftClockPoint p{},q{};assert(!lift_frame_clock_endpoint(99,1,&p));lift_frame_begin(99);lift_frame_cut(98,1);assert(!lift_frame_clock_endpoint(99,1,&p));lift_frame_cut(99,1);assert(!lift_frame_clock_endpoint(98,1,&p));assert(!lift_frame_clock_endpoint(99,2,&p));assert(!lift_frame_clock_endpoint(99,1,nullptr));assert(lift_frame_clock_endpoint(99,1,&p));assert(lift_frame_clock_endpoint(99,1,&q));assert(!memcmp(&p,&q,sizeof p));assert(p.before<=p.after&&p.cpu&&p.frequency==1000000000&&p.capture==99&&p.marker==7&&p.generation==8&&p.thread_generation==123&&p.rc==0);assert(frames[0].threads[0].ticks==p.cpu&&frames[0].threads[0].wall_end==p.after);mismatch=true;lift_frame_cut(99,2);assert(lift_frame_clock_endpoint(99,2,&p)&&p.rc==0xffff3325);mismatch=false;change=true;lift_frame_cut(99,3);assert(lift_frame_clock_endpoint(99,3,&p)&&p.rc==0xffff3319);assert(!lift_frame_clock_endpoint(99,2,&p));}
''')
cmd=['g++','-std=c++23','-O2','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(S/'runtime/switch/source'),str(cc),'-o',str(B/'test')];subprocess.run(cmd,check=True,capture_output=True);subprocess.run([str(B/'test')],check=True)
tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';joint=R/'out/t3602/objects/t3161_joint.o';assert joint.exists();subprocess.run([tool+'ld','-r',str(O/'t3187_frame.o'),str(joint),'-o',str(B/'joint-frame.o')],check=True,capture_output=True);nm=subprocess.check_output([tool+'nm',str(B/'joint-frame.o')],text=True);lines=[l for l in nm.splitlines() if l.endswith(' lift_frame_clock_endpoint')];assert len(lines)==1 and ' T ' in lines[0]
result=dict(status='PASS',real_frame_endpoint=True,checks=['missing/wrong capture/cut/null rejected','same stored clock reused byte-for-byte','ledger CPU and wall endpoint identical','registry lifetime generation retained','identity mismatch rc=0xffff3325','phase revision race rc=0xffff3319','Switch relocatable link actual T3602 joint resolves endpoint once'],graphics=False,clock='Switch: armGetSystemTick CNTPCT_EL0 and CNTFRQ_EL0; CPU svcGetInfo ThreadTickCount Total; host test uses CLOCK_MONOTONIC and CLOCK_THREAD_CPUTIME_ID, not Switch validation')
(O/'tests.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS directed endpoint and Switch partial link')
