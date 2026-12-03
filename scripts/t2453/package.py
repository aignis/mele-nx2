"""Prepare E1 launcher copies; does not execute them or access a device."""
from pathlib import Path
import json,shutil,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2453';G=O/'game';G.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((O/'verification.json').read_text());assert v['status']=='PASS_PREPARATION_QEMU_NOT_GAME'
for task in ['t2450','t2453']:
 dest=O/'tools'/task;dest.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(W/('scripts/'+task+'/monitor.py'),dest/'monitor.py')
base=R/'out/t2438-thor2/candidate';m=json.loads((O/'thor-manifest.json').read_text())
for n in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/n,G/n)
for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(base/n,G/n)
for n in ['launch','run','collect']:
 s=(base/(n+'.py')).read_text().replace('t2438-thor2/candidate','t2453/game').replace("task='T2328'","task='T2453'").replace('PASS_AF_THOR2_MEASURED','PASS_ACTIVE_ROUTE_OBSERVED').replace('semantic_stability_complete','active_route_complete').replace('semantic_check_failed','active_route_failed')
 if n=='collect':
  s=s.replace("env=dict(json.loads((R/'out/t1931-thor133/startup-proof.json').read_text())['environment']);","env=dict(json.loads((R/'out/t1931-thor133/startup-proof.json').read_text())['environment']);env.update(ME1_NATIVE_THREADS='1',ME1_FAST_HLE='1',ME1_FAST_TIER2='1',ME1_RING_WITNESS='1',ME1_ACTIVE_ARM=remote+'/t2453.arm');")
  s=s.replace("'t1984-state.jsonl']","'t1984-state.jsonl','active-pad.jsonl']")
  s=s.replace('Only console-save working copy and CROSS-only intervals; no alternate route, renderer or NRO','Console-save working copy, CROSS navigation then active stick route; SIGINT collection is not clean game exit; no NRO')
  s=s.replace('controlled SIGINT after typed restoration','controlled SIGINT after active route; not clean game exit')
 if n=='run':
  s=s.replace('Same preserved F3 ELF/corpus/runtime; console save working copy; CROSS only. Read-only typed reader, no guest-state writes. Stability of logical map/reciprocal pawn-controller/24-byte restored transform; not graphics or performance.','F4 stress ELF; corrected T2434 ring witness; initial saved-transform equality then active movement with reciprocal pawn/controller. See active-result.json. No performance, audio or clean-exit claim.')
 if n=='launch':
  s=s.replace('260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2',m['binary']['sha256'])
  s=s.replace("env=dict(prior['environment']);", "env=dict(prior['environment']);env.update(ME1_RING_WITNESS='1',ME1_ACTIVE_ARM=remote+'/t2453.arm');")
 if n=='run':
  start=s.index(" subprocess.run([sys.executable,str(O/'measure.py')")
  end=s.index('except Exception as error:',start)
  s=s[:start]+" subprocess.run([sys.executable,"+repr(str(O/'tools/t2453/monitor.py'))+"],check=True)\n"+s[end:]
 compile(s,str(G/(n+'.py')),'exec');(G/(n+'.py')).write_text(s)
print('PREPARED_NOT_EXECUTED',G/'run.py')
