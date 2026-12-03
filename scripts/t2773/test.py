from pathlib import Path
import subprocess,sys,json,tempfile
R=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True);Path("/tmp/me1-build").mkdir(parents=True,exist_ok=True);B=Path(tempfile.mkdtemp(prefix="t2773-",dir="/tmp/me1-build"));rows=[]
# Actual HUD prefix is independent of hidden monitor/menu content.
s=(R/'runtime/switch/source/lift_overlay.c').read_text();assert 'lift_calibration' not in s;assert 'if(lift_r0v3_ack_status)lift_r0v3_ack_status();' in s;body=s[s.index('void lift_overlay_get_hud_lines(char *dst,size_t n) {'):s.index('void lift_overlay_sample_system(void)')]
# T2771: compile C translation units separately; never constant-fold a local stub.
host='#include <stdio.h>\n#include <string.h>\n#include <assert.h>\nextern const char *lift_r0v3_status_text(void) __attribute__((weak));\nstatic void overlay_hud_lines_impl(char*d,size_t n){if(n)*d=0;}\n'+body
main='\nint main(void){\n char b[128];memset(b,0x55,sizeof b);lift_overlay_get_hud_lines(b,sizeof b);\n#ifdef EXPECT_PRESENT\n assert(strstr(b,"CP: ERROR E/S"));\n char tiny[2];lift_overlay_get_hud_lines(tiny,2);assert(tiny[1]==0);\n#else\n assert(b[0]==0);\n char tiny[2]={0x55,0x55};lift_overlay_get_hud_lines(tiny,2);assert(tiny[0]==0);\n#endif\n lift_overlay_get_hud_lines(0,0);\n return 0;\n}\n'
(B/'hud.c').write_text(host)
(B/'hud_stub.c').write_text('const char *lift_r0v3_status_text(void){return "CP: ERROR E/S";}\n')
flags=['cc','-std=c11','-fno-lto','-Wall','-Wextra','-Werror']
for src in ['hud','hud_stub']:
 subprocess.run([*flags,'-c',str(B/(src+'.c')),'-o',str(B/(src+'.o'))],check=True)
for variant in ['present','absent']:
 (B/'main.c').write_text('#include <assert.h>\n#include <stdio.h>\n#include <string.h>\nvoid lift_overlay_get_hud_lines(char*,size_t);\n'+main)
 subprocess.run([*flags,*(['-DEXPECT_PRESENT']if variant=='present'else []),'-c',str(B/'main.c'),'-o',str(B/'main.o')],check=True)
 subprocess.run([*flags,str(B/'main.o'),str(B/'hud.o'),*([str(B/'hud_stub.o')]if variant=='present'else []),'-o',str(B/variant)],check=True)
 subprocess.run([str(B/variant)],check=True)
 rows.append(dict(mode='host',scenario='actual_wrapper_'+variant,status='PASS'))
(O/'tests.json').write_text(json.dumps(dict(task='T2773',tests=rows,scope='Directed status/durability injection; no Owners reproduction or physical UI proof'),indent=2)+'\n');print('PASS',len(rows))
