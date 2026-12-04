"""Join actual session reservation to the candidate producer bank."""
from pathlib import Path
import subprocess,json
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3225';O.mkdir(exist_ok=True)
s=(W/'scripts/t3216/bank.py').read_text();s=s.replace("O=R/'out/t3216';B=Path('/tmp/me1-build/t3216')","O=R/'out/t3225';B=Path('/tmp/me1-build/t3225')");s=s.replace("(O/'plan.json')","(R/'out/t3216/plan.json')").replace("(O/'link-selection.json')","(R/'out/t3216/link-selection.json')");s=s.replace("'out/t3216'","'out/t3225'").replace("'/tmp/me1-build/t3216/bank'","'/tmp/me1-build/t3225/bank'")
# Insert independent session integration into generated source before compile.
insert=r'''
# Restore candidate session C source; retain combined helper header already present.
session_row=next(r for r in selected['objects']if r['member']=='lift_session.o');session_rec=json.loads(Path(session_row['receipt']).read_text());rr=session_rec['sources'][0];(S/rr['git_path']).write_bytes(subprocess.check_output(G+['show',rr['commit']+':'+rr['git_path']]))
(S/'runtime/switch/source/capture.h').write_text('static inline void pf_switch_stop(void){}\nstatic inline void pf_switch_failure(void){}\n'.replace('\\n','\n'))
for gp in ['runtime/switch/source/t3187_frame.cpp','runtime/switch/source/t2736/capture.cpp']:(S/gp).write_bytes(subprocess.check_output(G+['show','2d536466:'+gp]))
stubs=S/'scripts/t3213/stubs.cpp';body=stubs.read_text();body='\n'.join(l for l in body.splitlines()if not any(x in l for x in ['const char* lift_session_build','const char* lift_session_run','void lift_session_log_line']));stubs.write_text(body)
fixture=S/'scripts/t3213/fixture.cpp';body=fixture.read_text();body='\n'.join(l for l in body.splitlines()if 'extern "C" int lift_session_path'not in l)
build=(R/'out/t3216/T3158-T3216-ME1.nro').read_bytes()[0x40:0x50].hex();body='#include "lift_session.h"\nstatic const char* bank_path(const char* name){static char path[1024];assert(lift_session_path(path,sizeof path,name));return path;}\n'+body
body=body.replace('static const char* bank_path', '#include <cassert>\nstatic const char* bank_path')
body=body.replace('bank_mode(argv[1]);','bank_mode(argv[1]);assert(lift_session_reserve("session-runs","'+build+'",100,200));')
for name in ['joint-main.jsonl','scene-mark.json']:body=body.replace('"sdmc:/switch/'+name+'"','bank_path("'+name+'")')
fixture.write_text(body)
'''
# raw text above is code for the outer runner; preserve actual newlines in source writes.
insert=insert.replace("'\\n'.join","'\n'.join") if False else insert
s=s.replace("p=S/'scripts/t3213/test.py'",insert+"\np=S/'scripts/t3213/test.py'")
s=s.replace("p.write_text(s);subprocess.run",'''s=s.replace("['lift_capture_context','lift_capture_exit','lift_scene_observe','lift_calibration']","['lift_capture_context','lift_capture_exit','lift_scene_observe','lift_calibration','lift_session']")
s=s.replace("'-std=c11'","'-std=c11','-ffunction-sections','-fdata-sections'")
s=s.replace("exec(compile(s,'CP-plus-real-joint-module','exec'))", "s=s.replace('void lift_profile_mark(uint64_t ms){(void)ms;}','')\\n"+"s=s.replace('void lift_overlay_log(const char *fmt,...){(void)fmt;}','void lift_overlay_log(const char *fmt,...){char msg[256];va_list ap;va_start(ap,fmt);vsnprintf(msg,sizeof msg,fmt,ap);va_end(ap);lift_session_log_line(msg);}')\\n"+"s=s.replace('#include <stdio.h>','#include <stdio.h>\\\\n#include <stdarg.h>\\\\n#include \\\"lift_session.h\\\"')\\n"+"exec(compile(s,'CP-plus-real-joint-module','exec'))")
p.write_text(s);subprocess.run''')
p=O/'runner.py';p.write_text(s);subprocess.run(['python3',str(p)],check=True)

