"""Clone only E1 launch recipes and read-only observers; never execute them."""
from pathlib import Path
import json,shutil,ast
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2457-combined-stress';B=R/'out/t2453';G=O/'game'
def main():
 G.mkdir(exist_ok=True);m=json.loads((O/'thor-manifest.json').read_text());old=json.loads((B/'thor-manifest.json').read_text())
 for name in ['thor-manifest.json','symbols.json']:shutil.copyfile(O/name,G/name)
 for name in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(B/'game'/name,G/name)
 for source in (B/'tools').rglob('*.py'):
  dest=O/'tools'/source.relative_to(B/'tools');dest.parent.mkdir(parents=True,exist_ok=True);s=source.read_text().replace('out/t2453/game','out/t2457-combined-stress/game');ast.parse(s);dest.write_text(s)
 for name in ['launch','run','collect']:
  s=(B/'game'/(name+'.py')).read_text().replace('t2453/game','t2457-combined-stress/game').replace('out/t2453/tools','out/t2457-combined-stress/tools').replace(old['binary']['sha256'],m['binary']['sha256'])
  if name=='launch':
   needle="env=dict(prior['environment']);";assert needle in s;s=s.replace(needle,needle+"env.update(ME1_AUDIO_TRACE=remote+'/audio-trace.jsonl');")
  ast.parse(s);(G/(name+'.py')).write_text(s)
 print('PREPARED E1 run.py; original observer unchanged; added ME1_AUDIO_TRACE; audio file collection required after quiescence')
if __name__=='__main__':main()
