from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[2]
inc=root/'renderer/switch_videocore/include'
with tempfile.TemporaryDirectory() as tmp:
 for source in [root/'tests/t472/hud_test.cpp',root/'renderer/switch_videocore/tests/t377_hud_test.cpp']:
  cmd=['g++','-std=c++20','-O2','-DVK_NO_PROTOTYPES','-I'+str(inc),str(source),'-o',tmp+'/test']
  if source.name.startswith('t377'):
   stub=Path(tmp)/'stub.cpp';stub.write_text('#include "t8_diag_switches.h"\nextern "C" int t8_diag_get_breakdown(T8DiagBreakdown*b){*b={};return 0;}')
   cmd.append(str(stub))
  subprocess.run(cmd,check=True);subprocess.run([tmp+'/test'],check=True)
