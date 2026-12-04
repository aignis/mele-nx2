"""Reproduce T3274 prompt coexistence with exact selected CP status function."""
from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3276';O.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p]).decode('utf-8-sig')
def function(s,name):
 a=s.index(name);b=s.index('{',a);i=b+1;depth=1
 while depth:depth+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[a:i]
receipt=json.loads((R/'out/t3274/receipt.json').read_text());manifest=json.loads((R/receipt['manifest']).read_text());verified=[]
for f in manifest['files']:
 p=R/f['local'].replace('\\','/');data=p.read_bytes();assert len(data)==f['bytes'] and hashlib.sha256(data).hexdigest()==f['sha256'];verified.append(f['sha256'])
sel=json.loads((R/'out/t3264/link-selection.json').read_text());row=next(x for x in sel['objects'] if x['member']=='r0v3_capture.o');rec=json.loads(Path(row['receipt']).read_text());sr=next(x for x in rec['sources'] if x['git_path'].endswith('capture.cpp'));source=blob(sr['commit'],sr['git_path']);status=function(source,'extern "C" const char* lift_r0v3_status_text()')
assert 'CP: OFF - Marcar tramo [A]: solicitar captura' in status
s=(W/'scripts/t3263/test.py').read_text(encoding='utf-8-sig').replace('t3263','t3276').replace('refs/heads/e2/t3276-off-final-bank','refs/heads/e2/t3276-mark-prompt')
point="(O/'bank-generator.py').write_text(s)"
replacement='''\n#include <atomic>\n'''
# The exact function runs in OFF state; unrelated manual/capture dependencies are mocked.
prefix='''static std::atomic<unsigned> visible{0},failure{0};
static struct {bool manual=false;std::atomic<unsigned> completed{0},selected{0};} ticket_capture;
static bool joint_cut_ready(){return true;}static bool r0p_closed_ok(){return true;}static bool r0s_closed_ok(){return true;}static bool r0seg_closed_ok(){return true;}static bool r0x_closed_ok(){return true;}
'''
patch="\ns=s.replace('#define VK_NO_PROTOTYPES','#include <atomic>\\n#define VK_NO_PROTOTYPES')\ns=s.replace('const char* lift_r0v3_status_text(){return \"\";}',"+repr(prefix+status)+")\n"
# Compile real menu input core alongside fixture (runtime Switch-only wiring is not executed).
patch+="s=s.replace(\"B/'facade.cpp',\",\"B/'facade.cpp',W/'runtime/switch/source/lift_overlay.c',\")\n"
patch+="s=s.replace('void pf_switch_stop(void){}','#include \"lift_overlay.h\"\\nvoid pf_switch_stop(void){}')\n"
patch+="s=s.replace(' lift_session_log_line(\"OVERLAY MARK', ' LiftOverlay menu;lift_overlay_init(&menu);menu.open=1;menu.selected=3;lift_overlay_input(&menu,OVERLAY_A,100000000000ull);assert(menu.marker==1 && menu.open==1);puts(\"MENU_REMAINS_OPEN_AFTER_A\");\\n lift_session_log_line(\"OVERLAY MARK')\n"
s=s.replace(point,patch+'\n'+point);(O/'driver.py').write_text(s)
exec(compile(s,'T3276 prompt reproduction','exec'),dict(__file__=str(W/'scripts/t3276/test.py'),__name__='__main__'))
result=json.loads((O/'result.json').read_text());result.update(task='T3276',physical_receipt=receipt,verified_originals=len(verified),cp_status_source=sr,prompt_source='Selected CP status function case visible=0; independent of OFF timer. Menu mark row is also unconditional and marking leaves menu open.',physical_limit='No screenshot or logged HUD/open-state in originals identifies which A prompt user saw. MARK and six later SAMPLER rows prove start only; no DONE/RUN_END.',bank_limit='Exact selected status function with CP OFF state; manual capture dependencies, time, profile and SDK mocked. Real menu core, session/SAMPLER/IO and HUD rasterizer.');(O/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS original hashes and coexistence reproduction; diagnosis does not infer physical final screen or closure')
