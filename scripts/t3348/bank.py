import subprocess,json
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3348');O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3348-bank');B.mkdir(exist_ok=True)
s=(W/'runtime/switch/source/lift_overlay.c').read_text();provider=s[s.index('static unsigned g_settings_lock;'):s.index('static const char *const config_path=')]
h=W/'renderer/base133/layers/01'
code='#include <cstdio>\n#include <mutex>\n#include <array>\n#include <cassert>\n#include "lift_renderer_settings.h"\nstruct {struct {unsigned fps,hud,resolution;}config;}g_ui;unsigned g_resolution_applied;\n'+provider+'''
unsigned phase;uint64_t lift_capture_reserved_id(){return 1;}
extern "C" unsigned lift_capture_phase(){return phase;}
extern "C" int lift_vc_renderer_settings_snapshot(LiftRendererSettings* s){s->sampled_ns=100;return lift_runtime_renderer_settings_snapshot(&s->runtime);}
#include "t3348_settings_phases.h"
int main(){LiftRendererRuntimeSettings r{};r.size=sizeof(r);r.version=1;assert(!lift_runtime_renderer_settings_snapshot(&r));
g_ui.config={60,1,1};settings_publish();assert(lift_runtime_renderer_settings_snapshot(&r));assert(r.requested_height==720&&r.config_status==LRS_PENDING&&!(r.valid&LRS_FPS_EFFECTIVE));auto rev=r.revision;
g_ui.config.fps=30;settings_publish();g_ui.config.fps=60;settings_publish();assert(lift_runtime_renderer_settings_snapshot(&r)&&r.revision==rev+2);
for(phase=0;phase<6;phase++){T3348::Observe();T3348::Observe();}T3348::Write(stdout);assert(T3348::used==6);}
'''
# The production consumer initializes the outer ABI; initialize inner ABI in this renderer test adapter.
code=code.replace('s->sampled_ns=100;', 's->sampled_ns=100;s->runtime.size=sizeof(s->runtime);s->runtime.version=1;')
(B/'bank.cpp').write_text(code)
subprocess.run(['g++','-std=c++17','-pthread','-I'+str(h),str(B/'bank.cpp'),'-o',str(B/'bank')],check=True)
r=subprocess.run([str(B/'bank')],check=True,capture_output=True,text=True);(O/'bank.jsonl').write_text(r.stdout)
rows=[json.loads(x)for x in r.stdout.splitlines()];assert [x['phase']for x in rows[:-1]]==list(range(6));assert all(x['requested_height']==720 and x['runtime_revision']==3 for x in rows[:-1]);print('PASS provider unknown/applied masks, ABA revision and six phase records; renderer snapshot adapter controlled')
