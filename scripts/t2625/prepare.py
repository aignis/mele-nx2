from pathlib import Path
import subprocess,json,hashlib,shutil
W=Path.cwd();R=Path('V:/masseffect/me1-sw2');O=R/'out/t2625-math';O.mkdir(exist_ok=True)
recipe=json.loads(subprocess.check_output(['git','show','f68da6bc:metadata/tasks/T2592/thor-recipe.json'],text=True));(O/'recipe.json').write_text(json.dumps(recipe,indent=2))
A=R/'out/t2555-thor-c-emitter/run-0-off';clock=(R/'out/t2597-thor-tree/pair-run-0-off/measure.py').read_text();clock=clock[clock.index('  while time.monotonic()<deadline:'):clock.index("  end=snapshot")]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for mode,path,h in [('off',R/'out/t2438-f4-thor',recipe['off']['sha256']),('on',R/'out/t2592-thor-01',recipe['on_sha256'])]:
 assert sha(path/'thor.elf')==h
 for i in range(0 if mode=='off'else 1,16,2):
  d=O/('pair-run-'+str(i)+'-'+mode);d.mkdir(exist_ok=False);rel=d.relative_to(R/'out').as_posix()
  for n in ['save-inventory.json','heap-test.json','task-test.json','analyze.py']:shutil.copyfile(A/n,d/n)
  for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(path/n,d/n)
  for n in ['launch.py','run.py','collect.py','measure.py']:
   s=(A/n).read_text().replace('t2555-thor-c-emitter/run-0-off',rel).replace('38577a8c74ef6613fb7334f01975ecfed63d6e757c387797f0611aafdad52375',h)
   if n=='measure.py':
    s=s.replace(",(syms['t2548_enabled'],4)",'').replace("assert int.from_bytes(m[syms['t2548_enabled']],'little')==0;",'')
    s=s.replace(' --duration 185 ', ' --duration 60 ').replace('  while time.monotonic()<deadline:time.sleep(min(1,deadline-time.monotonic()))\n',clock)
   if n=='run.py':s=s.replace("'nosample'","'sample'")
   compile(s,str(d/n),'exec');(d/n).write_text(s)
s=subprocess.check_output(['git','show','e1/t2597-thor-complete-tree:scripts/t2597/run.py'],text=True).replace('out/t2597-thor-tree','out/t2625-math');(W/'scripts/t2625/run.py').write_text(s)
print('PREPARED_16_RUNS_EXACT_BINARIES')
