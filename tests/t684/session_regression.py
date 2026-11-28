#!/usr/bin/env python3
# Reuse the existing sampler/SD regression with aggregate observations enabled.
# The historical test writes a now-unused build-id header. Apply the current
# mapped NRO header to the fixture reference, leaving the production decoder intact.
from pathlib import Path
import subprocess,sys,runpy,json,tempfile
r=Path(__file__).resolve().parents[2];o=r/'out/t684/session-instrumented';o.mkdir(parents=True,exist_ok=True)
results_dir=o
o=Path(tempfile.mkdtemp(prefix='correlation-',dir=o))
original_run=subprocess.run
injection='lift_audio_cadence_3d_open(0,1024,2,2);lift_audio_cadence_3d_link(0,0x10001);lift_audio_cadence_pop(0,2);lift_audio_cadence_played(2);lift_audio_cadence_begin(0,1024,1000000,0);lift_audio_cadence_end(0,1024,1000000,1000100,4);lift_audio_cadence_release(0,21333333,4);lift_audio_cadence_3d(0,LAC_ADVANCE,1024,2,0,1,0,0,1,100);'
def run(cmd,*a,**kw):
 cmd=list(cmd)
 if str(cmd[0])=='cc':
  if any(str(x).endswith('/io_audio_driver.c') for x in cmd):cmd.insert(1,'-D_start=audio_test_nro_header')
  for i,x in enumerate(cmd):
   if str(x).endswith(('/audio_driver.c','/io_audio_driver.c')):
    f=Path(x);copy=o/f.name;copy.write_text('#include "lift_audio_cadence.h"'+chr(10)+f.read_text().replace('lift_audio_diag_add(0,AD_OUTPUT,7);','lift_audio_diag_add(0,AD_OUTPUT,7);'+injection));cmd[i]=str(copy)
    if f.name=='io_audio_driver.c':
     with copy.open('a') as output:output.write(chr(10)+'const unsigned char audio_test_nro_header[96] = {'+','.join('[0x%x]=%d'%(i,v) for i,v in list(enumerate(b'NRO0',0x10))+list(enumerate(bytes.fromhex('0123456789abcdef0123456789abcdef'),0x40)))+'};'+chr(10))
 return original_run(cmd,*a,**kw)
subprocess.run=run;sys.argv=[str(r/'tests/e2_session/test_audio_session.py'),str(o)]
runpy.run_path(sys.argv[0],run_name='__main__')
logs=[o/'normal.log',o/'incomplete.log',o/'limit.log',o/'sdmc:/me1/runs/0123456789abcdef0123456789abcdef/00000000000000010000000000000002/t8-telemetry.log']
for f in logs:
 text=f.read_text();assert text.count('LIFT_AUDIO_CLOCK ')==text.count('LIFT_AUDIO_STATS '),f
 assert text.count('LIFT_AUDIO_3D_OPEN ')==text.count('LIFT_AUDIO_STATS '),f
 assert 'buffer_mode=2 audioout_handle=65537 slot=1' in text,f
 assert 'popped_frames=256 played_frames=256' in text,f
 assert text.count('LIFT_AUDIO_SOURCE ')==text.count('LIFT_AUDIO_STATS '),f
 assert text.count('LIFT_AUDIO_3D_CLOCK ')==text.count('LIFT_AUDIO_STATS '),f
(results_dir/'results.json').write_text(json.dumps({str(f):f.stat().st_size for f in logs},indent=2)+chr(10))
print('T684_AGGREGATES_5S_SESSION_LIMIT_AND_SD_IDENTITY_PASS')
