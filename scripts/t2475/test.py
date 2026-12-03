"""Offline regression only: ELF F4 rebound as a candidate; no launcher executed."""
from pathlib import Path
import subprocess,sys,json,ast,hashlib,importlib.util,tempfile
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2475-offline'
subprocess.run([sys.executable,str(W/'scripts/t2475/prepare.py'),'--candidate-elf',str(R/'out/t2438-f4-thor/thor.elf'),'--candidate-identity',str(R/'out/t2438-f4-thor/identity.json'),'--output','t2475-offline'],check=True)
x=json.loads((O/'preparation.json').read_text());assert x['status']=='PAIRED_LAUNCHERS_BOUND_NOT_EXECUTED';assert x['identities']['control']==x['identities']['candidate']
for side in ['control','candidate']:
 d=O/side
 for p in d.glob('*.py'):ast.parse(p.read_text())
 text=(d/'measure.py').read_text();assert 'time.sleep(30)' in text and 'range(3)' in text and 'time.monotonic()+60' in text
 assert 't2438-thor2/candidate' not in (d/'run.py').read_text()
 assert json.loads((d/'symbols.json').read_text())==json.loads((R/'out/t2438-thor2/candidate/symbols.json').read_text())
 assert json.loads((d/'thor-manifest.json').read_text())['ret_probe']==json.loads((R/'out/t2438-f4-thor/thor-manifest.json').read_text())['ret_probe']
 assert not (d/'monitor.started').exists() and not (d/'game-attempt.launched').exists()
spec=importlib.util.spec_from_file_location('analysis',W/'scripts/t2328/analyze.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
# Existing F4 snapshots are input fixtures only; output goes into our own directory.
d=O/'reducer-fixture';d.mkdir(exist_ok=True);(d/'snapshots.jsonl').write_bytes((R/'out/t2438-thor2/candidate/snapshots.jsonl').read_bytes());module.analyze(d)
y=json.loads((d/'results.json').read_text());assert len(y['windows'])==3 and y['summary']['submitflip_s']['sd']>=0
assert all(w['threads'] and all('cpu_ms_frame' in t for t in w['threads'].values()) for w in y['windows'])
(O/'offline.json').write_text(json.dumps(dict(status='PASS',device_access=False,E1_tests_repeated=False,checks=['F4 identity equality','probe words and label offsets','symbols','save bytes','AST','30+3x60 protocol','historical F4 reducer fixture with thread CPU/frame and dispersion']),indent=2)+'\n')
print('PASS_OFFLINE_NO_DEVICE_NO_E1_TESTS')
