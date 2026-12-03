from pathlib import Path
import subprocess,tempfile,json,sys
r=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True)
s=(r/'runtime/switch/source/lift_overlay.c').read_text();body=s[s.index('void lift_overlay_get_hud_lines(char *dst,size_t n) {'):s.index('void lift_overlay_sample_system(void)')]
test='''#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "lift_calibration_visible.h"
static unsigned state;
const char *lift_calibration_status_text(void){return lift_cal_visible_text(state);}
static void overlay_hud_lines_impl(char *d,size_t n){if(n)*d=0;}
'''+body+'''
int main(void){
 char b[256];
 for(unsigned st=0;st<=CAL_VIS_INIT;st++){state=st;lift_overlay_get_hud_lines(b,sizeof b);assert(strstr(b,"CAL:")!=0);}
 state=CAL_VIS_VALID;lift_overlay_get_hud_lines(b,sizeof b);assert(strstr(b,"CAPTURADO completo")&&strstr(b,"NO acreditada"));
 state=CAL_VIS_INCOMPLETE;lift_overlay_get_hud_lines(b,sizeof b);assert(strstr(b,"INCOMPLETA"));
 for(unsigned bits=0;bits<64;bits++)assert(lift_cal_visible_result(0,1,1,1,1,bits)==(bits==63?CAL_VIS_VALID:CAL_VIS_INCOMPLETE));
 assert(lift_cal_visible_result(1,1,1,1,1,63)==CAL_VIS_IO);
 for(unsigned i=0;i<4;i++){int v[4]={1,1,1,1};v[i]=0;assert(lift_cal_visible_result(0,v[0],v[1],v[2],v[3],63)==CAL_VIS_INCOMPLETE);}
 char tiny[2];lift_overlay_get_hud_lines(tiny,sizeof tiny);assert(tiny[1]==0);lift_overlay_get_hud_lines(0,0);
 puts("PASS states8 fields64 gates4 hidden-monitor prefix truncation");
}
'''
b=Path(tempfile.mkdtemp(prefix='t2763-',dir='/tmp/me1-build'));(b/'test.c').write_text(test)
p=subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I'+str(r/'runtime/switch/source'),str(b/'test.c'),'-o',str(b/'test')],capture_output=True,text=True);assert p.returncode==0,p.stderr
p=subprocess.run([str(b/'test')],capture_output=True,text=True);assert p.returncode==0,p.stderr
(o/'tests.json').write_text(json.dumps(dict(task='T2763',status='PASS',stdout=p.stdout,scope='Actual overlay wrapper with hidden-HUD stub; state classification. Not physical presentation or scene evidence.'),indent=2)+'\n');print(p.stdout)
