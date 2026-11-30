from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];T=R/'tests/t1288';O=R/'out/t1288';O.mkdir(parents=True,exist_ok=True)
H=Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree')
def run(c):subprocess.run(list(map(str,c)),check=True)
for variant,source in [('reference',T/'reference108.c'),('candidate',R/'runtime/switch/source/lift_overlay.c')]:
 s=source.read_text();fn=s[s.index('void lift_overlay_get_hud_lines('):s.index('void lift_overlay_sample_system(')]
 pre="""#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stddef.h>
#include "lift_overlay.h"
int lift_overlay_cpu_metrics_line(char*,size_t,unsigned);
static unsigned g_fps=60,g_open=1,g_selected,g_submenu,g_apm_rc,g_apm_active,g_low,g_frame,g_battery,g_temp,g_docked,g_config_save_error,g_resolution_error,g_resolution_pending,g_resolution_applied;
unsigned enabled;
unsigned lift_overlay_hud_mode(void){return 1;}
unsigned lift_overlay_is_open(void){return g_open;}
unsigned lift_overlay_apm_mode(void){return 0;}
unsigned lift_overlay_revision(void){static unsigned v;return ++v;}
unsigned lift_overlay_refresh_ms(void){return 1000;}
uint64_t runtime_now(void){return 1;}
uint64_t lift_overlay_clk_gpu_mhz(void){return 1000;}
unsigned (*lift_overlay_shader_count)(void);
void lift_perf_clock_format(char*b,size_t n){snprintf(b,n,"clk_cpu_mhz=1000 clk_gpu_mhz=1000 clk_emc_mhz=1000 clk_rc=0x0");}
unsigned lift_registered_cpu_enabled(void){return enabled;}
void lift_registered_cpu_format(char*b,size_t n){snprintf(b,n,"CPU accounting preserved");}
void lift_overlay_diagnostic_line(unsigned i,char*b,size_t n){
 if(i==8)snprintf(b,n,"EOS COMPLETE CS=18446744073709551615 PS=18446744073709551615 GDS=18446744073709551615");
 else if(i==7)snprintf(b,n,"COMPLETE rechazos=4294967295");
 else snprintf(b,n,"Diagnostic %u state=ON",i);
}
void set_ui(unsigned sub,unsigned sel,unsigned cpu){g_submenu=sub;g_selected=sel;enabled=cpu;}
"""
 (O/(variant+'.c')).write_text(pre+fn)
 run(['gcc','-O2','-ffunction-sections','-I'+str(R/'runtime/switch/source'),'-c',source,'-o',O/(variant+'-input.o')])
 run(['gcc','-O2','-I'+str(R/'runtime/switch/source'),'-c',O/(variant+'.c'),'-o',O/(variant+'.o')])
 run(['g++','-O2','-std=c++20','-ffunction-sections','-Wl,--gc-sections','-I'+str(R/'runtime/switch/source'),'-I'+str(H),T/'present.cpp',O/(variant+'.o'),O/(variant+'-input.o'),'-o',O/variant])
 with (O/(variant+'.log')).open('w') as f:subprocess.run([str(O/variant),variant,str(O)],stdout=f,stderr=f,check=True)
(O/'presentation.json').write_text(json.dumps(dict(status='PASS',renderer=str(H/'t8_fps_hud.h'),renderer_sha256=hashlib.sha256((H/'t8_fps_hud.h').read_bytes()).hexdigest(),reference='Selected row 11 lies beyond kMaxLines=16; bytes remain in actual State.text',candidate='Real input wrap in both directions, all selections, CPU OFF/ON, 720p/1080p, effective State buffer and rasterizer; selected glyph pixels verified',scope='host presentation, no physical Horizon claim'),indent=2))
