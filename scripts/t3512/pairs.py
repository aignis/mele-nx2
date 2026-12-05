"""Prepare AB/BA counterbalanced serial Thor windows from retained protocol."""
from pathlib import Path
import subprocess,json,hashlib,sys
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t3512';old=R/'out/t2864/pair-run-0-off';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert json.loads((O/'abi-equivalence.json').read_text())['status']=='PASS_IDENTICAL_EXECUTED_ABI_CONTRACTS'
base=R/'out/t3074';mh=json.loads((old/'thor-manifest.json').read_text())['binary']['sha256']
plan=[]
for i in range(16):
 mode=['off','on','on','off'][i%4];d=O/f'pair-run-{i}-{mode}';d.mkdir(exist_ok=True)
 assert not (d/'monitor.started').exists(),'No repeat of an attempted window'
 src=base if mode=='off' else O
 manifest=json.loads((src/'thor-manifest.json').read_text());h=manifest['binary']['sha256'];binary=Path(manifest['binary']['path'].replace('/mnt/v/','V:/'));assert sha(binary)==h
 for name in ['save-inventory.json','heap-test.json','task-test.json']:(d/name).write_bytes((old/name).read_bytes())
 for name in ['thor-manifest.json','symbols.json']:(d/name).write_bytes((src/name).read_bytes())
 for name in ['launch.py','run.py','collect.py','measure.py','analyze.py']:
  s=(old/name).read_text().replace('t2864/pair-run-0-off','t3512/'+d.name).replace(mh,h).replace('7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c',h)
  (d/name).write_text(s)
 plan.append(dict(leg=i,pair=i//2+1,mode=mode,directory=d.name,sha256=h))
(O/'pair-plan.json').write_text(json.dumps(dict(task='T3513',order='AB BA AB BA AB BA AB BA',stabilization_seconds=30,measurement_seconds=60,plan=plan,scope='CPU principal ms per SubmitFlip publication; no renderer'),indent=2));print('PREPARED_8_AB_BA_PAIRS')
