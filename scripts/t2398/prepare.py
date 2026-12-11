"""Prepare paired THOR-2 attempts from existing T2328 recipes; no launch."""
from pathlib import Path
import json,shutil,hashlib,subprocess
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2398'
O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for variant,source,expected in [('control',R/'out/t2328-af-variant','e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3'),('candidate',R/'out/t2396-linux42','c485b7c97a7a70122e12cb8da15340d356316fb9b1f44013969ea03c680b9095')]:
 out=O/variant;out.mkdir(exist_ok=True)
 m=json.loads((source/'thor-manifest.json').read_text());exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert sha(exe)==expected==m['binary']['sha256']
 for name in ['thor-manifest.json','symbols.json']:shutil.copyfile(source/name,out/name)
 for name in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(R/'out/t2328-af-variant'/name,out/name)
 for name in ['launch','run','collect']:
  text=(W/f'scripts/t2328/{name}.py').read_text().replace('t2328-af-variant','t2398/'+variant)
  # Gate applies to preserved control; replacement candidate has T2396 identity/map certification.
  if name=='launch':
   text=text.replace("assert json.loads((O/'qemu64.json').read_text())['status']=='PASS_FRESH_QEMU64'", "assert json.loads((R/'out/t2396-linux42/verification.json').read_text())['status']=='IDENTITY_MAP_PASS_CANDIDATE_NOT_RUN'")
   text=text.replace("assert json.loads((O/'inventory.json').read_text())['sites']==8300", "assert m['binary']['sha256']=="+repr(expected))
   text=text.replace("env=dict(prior['environment']);", "env=dict(prior['environment']);env['ME1_NATIVE_THREADS']='1';")
  if name=='run':
   text=text.replace('W=Path(__file__).resolve().parents[2]', 'W=Path('+repr(str(W))+')')
   for module in ['launch','collect']:text=text.replace("str(W/'scripts/t2328/"+module+".py')",'str(O/'+repr(module+'.py')+')')
   # Stop monitoring dead/crashed process; no retry of a launched variant.
  (out/(name+'.py')).write_text(text)
 (out/'input-identity.json').write_text(json.dumps(dict(variant=variant,elf_sha256=expected,manifest_sha256=sha(out/'thor-manifest.json'),save_inventory_sha256=sha(out/'save-inventory.json'),environment={'ME1_NATIVE_THREADS':'1'},recipe='scripts/t2328/run.py + scripts/t2328/measure.py',limits=['Same preserved seed and CROSS-only restoration','Retired TLS call counters unavailable/null, never zero']),indent=2)+'\n')
print('PREPARED_PAIRED_NO_LAUNCH')
