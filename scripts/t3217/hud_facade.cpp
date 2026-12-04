#include <cstdio>
#include <cstring>
#include <cstdint>
#include <cassert>
#define T2624_TRACE 0
extern "C" {
static uint64_t g_low,g_frame;
static unsigned g_open,g_fps=60,g_apm_active,g_apm_rc,g_selected,g_submenu,g_resolution_pending,g_config_save_error,g_resolution_error,g_resolution_applied;
static int g_battery=-1,g_temp=-100000,g_docked=-1;
extern const char* lift_r0v3_status_text(void);
extern const char* lift_scene_status_text(void);
extern unsigned bank_open(void);
extern uint64_t bank_visual_now_ns(void);
static uint64_t runtime_now(void){assert(!bank_open());return bank_visual_now_ns();}
unsigned lift_overlay_refresh_ms(void){return 1000;}
unsigned lift_overlay_hud_mode(void){return 1;}
static unsigned lift_overlay_apm_mode(void){return 0;}
static unsigned(*lift_overlay_shader_count)(void);
static void(*lift_overlay_diagnostic_line)(unsigned,char*,size_t);
uint64_t lift_overlay_clk_gpu_mhz(void){return 0;}
void lift_perf_clock_format(char* p,size_t n){snprintf(p,n,"clk_cpu_mhz=0 clk_gpu_mhz=0 clk_emc_mhz=0 clk_rc=0x0");}
static void lift_overlay_resolution_line(char*,size_t,unsigned,unsigned){assert(false);}
static void overlay_menu_rows(char*,size_t,char[][128],unsigned,unsigned){assert(false);}
// Exact selected lift_overlay_get_hud_lines body is appended by visual_bank.py.
