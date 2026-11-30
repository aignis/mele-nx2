from pathlib import Path
import shutil,subprocess,tempfile,difflib,hashlib,json
HERE=Path(__file__).parent;O=Path('/mnt/v/masseffect/me1-sw2/out/122-savedata-real');S=O/'source';S.mkdir(exist_ok=True)
for n in ['lift_savedata.c','lift_savedata.h','check.c']:shutil.copy2(HERE/n,S/n)
b=(O/'reference/sw_libc_shims.c').read_text();s=b.replace('#include "hle_call.h"','#include "hle_call.h"\n#include "lift_savedata.h"');anchor='    if (!name) return 0;';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\n    uint64_t savedata_result;\n    if(lift_savedata_hle(name,a,guest,GUEST_SIZE,&savedata_result))return savedata_result;');(S/'sw_libc_shims.c').write_text(s)
(O/'delta.patch').write_text(''.join(difflib.unified_diff(b.splitlines(True),s.splitlines(True),fromfile='a/sw_libc_shims.c',tofile='b/sw_libc_shims.c')))
cmd=['gcc','-std=gnu11','-O1','-g','-pthread','-fsanitize=address,undefined',str(S/'lift_savedata.c'),str(S/'check.c'),'-o','/tmp/t1458-check'];subprocess.run(cmd,check=True)
logs=[]
with tempfile.TemporaryDirectory(prefix='t1458-') as d:
 for mode in ['write','read']:
  r=subprocess.run(['/tmp/t1458-check',mode,d],capture_output=True,text=True);logs.append(mode+'\n'+r.stdout+r.stderr);assert r.returncode==0,r.stderr
(O/'pc-tests.log').write_text('\n'.join(logs));(O/'verification.json').write_text(json.dumps(dict(status='PROVISIONAL',kernel_persistence='PASS, distinct writer/reader processes, real /savedata0 path',sanitizers='ASan/UBSan',fios='NOT VALIDATED, save FIOS open explicitly unsupported',integration='NOT PERFORMED'),indent=2));print('PASS kernel persistence, provisional package only')
