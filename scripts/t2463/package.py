"""Prepare isolated E1 package only; no subprocess/device execution."""
from pathlib import Path
import hashlib,json,ast,importlib.util,shutil
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2463-anchored-monitor';G=O/'game'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert not O.exists(),'Use a new output; never overwrite a prepared/running attempt'
 spec=importlib.util.spec_from_file_location('patch',W/'scripts/t2462/patch.py');patch=importlib.util.module_from_spec(spec);spec.loader.exec_module(patch)
 sources={};generated={}
 def source(p):
  sources[str(p)]=sha(p);return p.read_text()
 def write(p,s):
  p.parent.mkdir(parents=True,exist_ok=True)
  if p.suffix=='.py':ast.parse(s)
  p.write_text(s);generated[str(p)]=sha(p)
 base=R/'out/t2458/game3';G.mkdir(parents=True)
 for n in ['thor-manifest.json','symbols.json','save-inventory.json','heap-test.json','task-test.json']:
  p=base/n;source(p);shutil.copyfile(p,G/n);generated[str(G/n)]=sha(G/n)
 validator=O/'tools/t2462/monitor.py';write(validator,source(W/'scripts/t2462/monitor.py'))
 write(O/'tools/t2450/monitor.py',source(W/'scripts/t2450/monitor.py'))
 old=source(R/'out/t2458/tools/t2453/monitor.py')
 monitor=patch.patch(old,validator).replace('out/t2458/game3','out/t2463-anchored-monitor/game')
 assert [l for l in old.splitlines() if 'audio' in l]==[l for l in monitor.splitlines() if 'audio' in l]
 assert monitor.index('movement-boundary.json')<monitor.index("shell('touch '+remote+'/t2453.arm')")
 write(O/'tools/t2453/monitor.py',monitor)
 capture=source(Path('V:/masseffect/wt-e1-plan-runtime/scripts/t2458/monitor.py'))
 capture=capture.replace('out/t2458/repeat','out/t2463-anchored-monitor/audio').replace('out/t2458/game3','out/t2463-anchored-monitor/game').replace('out/t2458/tools','out/t2463-anchored-monitor/tools')
 (O/'audio').mkdir();write(O/'capture.py',capture)
 for n in ['launch','run','collect']:
  s=source(base/(n+'.py')).replace('t2458/game3','t2463-anchored-monitor/game')
  if n=='run':
   needle="'V:\\\\masseffect\\\\wt-e1-plan-runtime\\\\scripts\\\\t2458\\\\monitor.py'"
   assert needle in s;s=s.replace(needle,repr(str(O/'capture.py')))
  assert 'wt-e1-plan-runtime' not in s
  write(G/(n+'.py'),s)
 m=json.loads((G/'thor-manifest.json').read_text());elf=Path(m['binary']['path'].replace('/mnt/v/','V:/'))
 assert sha(elf)==m['binary']['sha256']=='7dcd9c6a096dcbebb98b2ce6669204ad8941caff03d10ea7040b4e6216bf161d'
 frozen=json.loads((W/'metadata/tasks/T2459/receipt.json').read_text())['artifacts']
 for b in frozen.values():assert sha(Path(b['path']))==b['sha256']
 assert all(sha(Path(p))==h for p,h in sources.items())
 receipt=dict(task='T2463',source_commit='2fd2ab28e44014a37d0a14851637a7140b8a4037',status='PREPARED_OFFLINE_NOT_EXECUTED',command=['python',str(G/'run.py')],binary=m['binary'],preserved_artifacts=frozen,sources=sources,generated=generated,movement_threshold=1,pre_arm_boundary='Fresh typed snapshot and vo_flips immediately before marker; validator requires <=0.5s capture_end-to-arm_request',audio='Original per-phase totals unchanged; original quiescent trace capture wrapper retained in separate output',limits=['E1 owns Thor; command only when released/authorized','No retrospective PASS of T2458','No ELF/NRO changes, no compilation, no Thor or FTP connection','Concurrent playback/audio acceptance remains pending'])
 (O/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n')
 p=W/'metadata/tasks/T2463';p.mkdir(parents=True,exist_ok=True);(p/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print('PASS new launcher/monitor/capture AST, exact source hashes, F4 artifact hashes; NOT EXECUTED')
if __name__=='__main__':main()
