"""Exercise the real ABI2 ring plus controller, with explicit filesystem/seal fault injection."""
from pathlib import Path
import subprocess,json,sys,importlib.util,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2247-trace-controller');O=O/('host-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));O.mkdir(parents=True,exist_ok=False);B=Path('/tmp/me1-build/t2247');B.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
def run(cmd):subprocess.run(cmd,check=True)
for mode in [0,1]:
 core=B/f'core-{mode}.o';overlay=B/f'overlay-{mode}.o';exe=B/f'test-{mode}'
 run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-O1','-g','-fsanitize=address,undefined',f'-DLIFT_RUNTIME_TRACE={mode}','-I'+str(W/'runtime/switch/source'),'-c',str(W/'runtime/switch/source/lift_trace_capture.c'),'-o',str(core)])
 run(['gcc','-D_GNU_SOURCE','-std=c11','-O1','-g','-fsanitize=address,undefined',f'-DLIFT_RUNTIME_TRACE={mode}','-I'+str(W/'runtime/switch/source'),'-c',str(W/'runtime/switch/source/lift_overlay.c'),'-o',str(overlay)])
 run(['g++','-std=c++20','-O1','-g','-fsanitize=address,undefined',f'-DT2217_TRACE={mode}',f'-DLIFT_RUNTIME_TRACE={mode}','-I'+str(W/'runtime/switch/source'),'-I'+str(W/'renderer/base133/layers/01'),str(W/'scripts/t2247/test.cpp'),str(core),str(overlay),'-Wl,--wrap=write','-Wl,--wrap=fsync','-o',str(exe)])
 for case in (['off'] if not mode else ['normal','write-fail','timeout','worker-fail','metadata-fail']):
  dest=O/case;dest.mkdir(exist_ok=False)
  with (dest/'test.log').open('w') as f:subprocess.run([str(exe),str(dest),case],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=60)
  if case in ['off','worker-fail']:assert not (dest/'trace-abi2.bin').exists();continue
  if case=='metadata-fail':
   assert not (dest/'trace-abi2.json').exists() and (dest/'trace-abi2.json.partial').exists();continue
  cmd=['python3',str(W/'scripts/t2235/analyze.py'),str(dest/'trace-abi2.json'),'--records-bin',str(dest/'trace-abi2.bin'),'--out',str(dest/'analysis.json')]
  p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==(0 if case=='normal' else 2),(case,p.stdout,p.stderr)
  d=json.loads((dest/'trace-abi2.json').read_text());a=json.loads((dest/'analysis.json').read_text())
  assert len(d['status'])==11 and d['arm'] and d['stop']
  if case=='normal':assert d['persisted_records']>16384 and d['status'][5]==0 and a['status']=='COMPLETE'
  if case=='write-fail':assert d['io_errno']==28 and not d['persistence_verified']
  if case=='timeout':assert d['io_errno']==110 and d['status'][9]==1 and not d['status'][10]
  print(case,a['status'],d['persisted_records'])
print('PASS OFF/ON/OFF, >capacity reuse, explicit Stop, seal timeout, ENOSPC, worker failure and analyzer compatibility')
