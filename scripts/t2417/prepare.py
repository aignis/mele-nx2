from pathlib import Path
import json,shutil,hashlib
from symbols import resolve
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2417'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for variant,source,active in [('clean','t2396-linux42',None),('off','t2406','0'),('on','t2406','1')]:
 out=O/variant;out.mkdir(exist_ok=True)
 if (out/'game-attempt.launched').exists():continue
 for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(R/'out'/source/n,out/n)
 for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(R/'out/t2328-af-variant'/n,out/n)
 m=json.loads((out/'thor-manifest.json').read_text());exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert sha(exe)==m['binary']['sha256']
 if variant in ['off','on']:resolve(exe,out)
 for name in ['launch','run','collect']:
  text=(W/f'scripts/t2328/{name}.py').read_text().replace('t2328-af-variant','t2417/'+variant)
  if name=='launch':
   text=text.replace("assert json.loads((O/'qemu64.json').read_text())['status']=='PASS_FRESH_QEMU64'", "assert json.loads((R/'out/t2406/bank-results.json').read_text())['status']=='PASS_IDENTICAL_GAME_HOOK_PATH_QEMU'")
   text=text.replace("assert json.loads((O/'inventory.json').read_text())['sites']==8300", "assert m['binary']['sha256']=="+repr(m['binary']['sha256']))
   env="env=dict(prior['environment']);env['ME1_NATIVE_THREADS']='1';"
   if active is not None:env+="env['ME1_RING_WITNESS']="+repr(active)+";"
   text=text.replace("env=dict(prior['environment']);",env)
  if name=='run':
   text=text.replace('W=Path(__file__).resolve().parents[2]', 'W=Path('+repr(str(W))+')')
   for module in ['launch','collect']:text=text.replace("str(W/'scripts/t2328/"+module+".py')",'str(O/'+repr(module+'.py')+')')
   text=text.replace("'t2417/"+variant+"','sample'","'t2417/"+variant+"','nosample'")
   if variant!='clean':text=text.replace("str(W/'scripts/t2328/measure.py')","str(W/'scripts/t2417/measure.py')")
   begin=text.index(" perf=shell('simpleperf report")
   end=text.index('\nexcept Exception',begin)
   text=text[:begin]+text[end:]
  (out/(name+'.py')).write_text(text)
 (out/'input-identity.json').write_text(json.dumps(dict(variant=variant,manifest_sha256=sha(out/'thor-manifest.json'),binary=m['binary'],witness=active,seed_sha256=sha(out/'save-inventory.json'),protocol='Existing CROSS restoration;30s stabilization +3x60s stationary Normandy;no simpleperf'),indent=2))
print('PREPARED')
