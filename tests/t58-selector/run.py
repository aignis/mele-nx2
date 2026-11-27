#!/usr/bin/env python3
"""Distinct process boots, shared persistent config, Horizon no-replace rename."""
from pathlib import Path
import ast,hashlib,json,os,subprocess,tempfile
r=Path(__file__).resolve().parents[2];out=r/'out/t58-selector';out.mkdir(parents=True,exist_ok=True)
# Reuse the adversarial archive fixture without executing the other test runner.
tree=ast.parse((r/'tests/t626/run.py').read_text());ns={};import struct
ns['struct']=struct
for node in tree.body:
 if isinstance(node,ast.FunctionDef) and node.name in ('fs','archive'):exec(compile(ast.Module(body=[node],type_ignores=[]),'fixture','exec'),ns)
def build(src,name):
 exe=out/name
 subprocess.run(['cc','-D_GNU_SOURCE','-std=c11','-Wall','-Wextra','-Werror','-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/bare'),str(r/'tests/t58-selector/process.c'),str(src),'-Wl,--wrap=rename','-Wl,--wrap=fwrite','-o',str(exe)],check=True)
 return exe
baseline=out/'baseline.c';baseline.write_bytes(subprocess.check_output(['git','show','5886ac98:runtime/switch/source/lift_overlay.c'],cwd=r))
old=build(baseline,'baseline');new=build(r/'runtime/switch/source/lift_overlay.c','fixed')
records=[]
with tempfile.TemporaryDirectory(prefix='selector-') as temp:
 t=Path(temp);cfg=t/'overlay.cfg';fixture=t/'coalesced';original=ns['archive']();fixture.write_bytes(original)
 legacy='hud=1\napm=0\nfps=60\n';cfg.write_text(legacy)
 foreign=t/'foreign.cfg';foreign.write_text('do not touch')
 def boot(exe,change=0,fail=False,data_fail=False):
  run=t/('run-'+str(len(records)));run.mkdir();env=os.environ.copy()
  if fail:env['FAIL_WRITE']='1'
  if data_fail:env['FAIL_DATA']='1'
  p=subprocess.run([str(exe),str(cfg),str(change),str(fixture)],cwd=run,env=env,text=True,capture_output=True)
  records.append({'exe':exe.name,'run':run.name,'rc':p.returncode,'text':p.stdout})
  return p,(run/'served.bin').read_bytes()
 p,b=boot(old,1);assert p.returncode==10 and 'pending=1 applied=0' in p.stdout and cfg.read_text()==legacy
 p,b=boot(old);assert 'pending=0 applied=0' in p.stdout
 p,b=boot(new,1);assert p.returncode==0 and 'save=1 pending=1 applied=0' in p.stdout and b==original
 p,b=boot(new);assert p.returncode==0 and 'pending=1 applied=1' in p.stdout and b==ns['archive'](modified=True)
 saved=cfg.read_bytes();p,b=boot(new,1,True);assert p.returncode==10 and cfg.read_bytes()==saved
 p,b=boot(new,1,data_fail=True);assert p.returncode==10 and cfg.read_bytes()==saved
 p,b=boot(new);assert 'pending=1 applied=1' in p.stdout
 p,b=boot(new,1);assert p.returncode==0
 p,b=boot(new);assert 'pending=0 applied=0' in p.stdout and b==original
 cfg.rename(str(cfg)+'.bak');p,b=boot(new);assert 'loaded=1 pending=0 applied=0' in p.stdout
 assert fixture.read_bytes()==original and foreign.read_text()=='do not touch'
(out/'results.json').write_text(json.dumps({'pass':True,'boots':records,'fixture_sha256':hashlib.sha256(original).hexdigest()},indent=2)+'\n')
print('PASS baseline reproduces loss; fixed distinct boots, pending/applied, Coalesced, legacy, write failure, backup recovery, foreign preservation')
