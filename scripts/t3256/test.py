"""Local OFF prototype. Real timer/IO exit; synthetic time, sampler, HUD and launcher."""
import hashlib,importlib.util,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3256';O.mkdir(exist_ok=True)
S=Path('/tmp/me1-build/t3256');S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
commit=subprocess.check_output(G+['rev-parse','entrega/2712-autobench'],text=True).strip()
sources={}
for name in ['lift_autobench.c','lift_autobench.h']:
 data=subprocess.check_output(G+['show',commit+':runtime/switch/source/'+name]);(S/name).write_bytes(data);sources[name]=dict(commit=commit,sha256=hashlib.sha256(data).hexdigest())
cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(S),'-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3256/fixture.c'),str(S/'lift_autobench.c'),str(W/'runtime/switch/source/lift_capture_exit.c'),'-o',str(S/'bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
spec=importlib.util.spec_from_file_location('reader',W/'scripts/t2677/extract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
results=[]
for case in ['normal','fail']:
 d=O/case;d.mkdir(exist_ok=True);p=subprocess.run([str(S/'bank'),case],cwd=d,capture_output=True,text=True);(d/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 assert 'HUD menu=0 OFF 99/100 s MIDIENDO' in p.stdout and 'HUD menu=0 OFF 100/100 s CERRANDO' in p.stdout
 assert 'BANK_LAUNCHER_RETURN' in p.stdout and (d/'session.log').read_text()=='RUN_END\n'
 if case=='normal':
  r=m.analyze(dict(run_dir=str(d),diagnostic='off'));assert r['eligible'];assert len(r['windows'])==3;assert all(w['seconds']==20 and w['frames']==200 for w in r['windows']);assert 'HUD menu=0 OFF GUARDADO' in p.stdout
  (d/'reader.json').write_text(json.dumps(r,indent=2))
 else:assert 'HUD menu=0 OFF ERROR E/S' in p.stdout and 'OFF GUARDADO' not in p.stdout
 results.append(dict(case=case,status='PASS',closed=True,launcher_callback=True))
for f in [W/'runtime/switch/source/lift_capture_exit.c',W/'scripts/t3256/fixture.c']:sources[f.name]=dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest())
(O/'result.json').write_text(json.dumps(dict(task='T3256',results=results,sources=sources,command=cmd,limits=['Local prototype only; no runtime HUD/mark wiring or NRO produced.','Synthetic time, frame/CPU telemetry, menu-closed HUD callback and launcher callback; no game, SDK or physical display executed.','No CP probe linked or enabled. Existing timer and real exit IO closure exercised; 2 s visible-result acknowledgement before launcher callback.']),indent=2)+'\n')
print('PASS: 100s, OFF windows 35-55/55-75/75-95, tracked close, RUN_END, menu-closed indicator, launcher callback, IO-fault error')
