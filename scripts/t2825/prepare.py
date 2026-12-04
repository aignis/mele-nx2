"""Prepare immutable serial pairs on corrected T2816, diagnostics OFF in both modes."""
from pathlib import Path
import subprocess,json,shutil,hashlib,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2825';src=R/'out/t2814/profile';oldsrc=R/'out/t2806/pair-run-0-off';old='93612fdbcd48ee86b62c82464d87c84f8daa37ae6033d4a65ed0229440854921'
assert json.loads((O/'build.json').read_text())['OFF_text_identical']
assert json.loads((O/'candidate-closure.json').read_text())['status']=='PASS_SCALAR_CLOSED_CHAIN'
assert json.loads((O/'switch-candidate-closure.json').read_text())['status']=='PASS_SCALAR_CLOSED_CHAIN'
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';d.mkdir(exist_ok=True);ctrl=O/'on' if i%2 else R/'out/t2814/control'
 assert not (d/'monitor.started').exists(),'Never overwrite an attempted window'
 for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(src/n,d/n)
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(ctrl/n,d/n)
 h=json.loads((d/'thor-manifest.json').read_text())['binary']['sha256']
 for n in ['launch.py','run.py','collect.py','measure.py','analyze.py']:
  t=(oldsrc/n).read_text().replace('t2806/pair-run-0-off','t2825/'+d.name).replace(old,h)
  t=t.replace('lift-host|pad-input|pad-absent','thor.elf|lift-host|pad-input|pad-absent|simpleperf')
  if n=='launch.py':t=t.replace("env['ME1_GFX_DIAG']='0'","env['ME1_BRIDGE_DIAG']='0';env['ME1_GFX_DIAG']='0'")
  if n=='run.py':t=t.replace("assert not (O/'monitor.started').exists();", "assert time.time()<"+str(datetime.datetime(2026,12,4,1,53,tzinfo=datetime.timezone.utc).timestamp())+", 'T2825 60min bound';assert not (O/'monitor.started').exists();")
  if n=='analyze.py':t=t.replace('identity=identities(records[0])',"identity=identities(d['window-1-start'])").replace('for i in [1,2,3]','for i in [1]')
  (d/n).write_text(t)
print('PREPARED_16_SERIAL_DIAG_OFF')
