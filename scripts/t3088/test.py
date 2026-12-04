import json,sys,subprocess
from pathlib import Path
import analyze as a
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
subprocess.run([sys.executable,str(Path(__file__).parents[1]/'t3087/test.py'),str(out/'example')],check=True)
specs=json.loads((out/'example/specs.json').read_text())
for spec in specs.values():
    p=Path(spec['run_dir'])/'t8-telemetry.log'
    lines=[]
    for line in p.read_text().splitlines():
        if 'SAMPLER seq=' in line:
            seq=int(line.split('SAMPLER seq=')[1].split()[0]);line+=f' present_bridge_valid=1 present_before={seq*100} present_after={seq*100}'
        lines.append(line)
    p.write_text('\n'.join(lines)+'\n')
sessions={k:a.recorded(v,out,k) for k,v in specs.items()}
assert a.m.compare(sessions)['eligible']
p=Path(specs['control']['run_dir'])/'t8-telemetry.log';original=p.read_text()
for bad in (original.replace('seq=8 ', 'seq=10 '), original.replace('present_after=800','present_after=801'), original.replace('present_bridge_valid=1','present_bridge_valid=0'), original.replace(' present_before=800',' present_before=801')):
    p.write_text(bad)
    try:r=a.recorded(specs['control'],out,'bad')
    except (ValueError,AssertionError):continue
    assert not r['eligible']
p.write_text(original)
(out/'specs.json').write_text(json.dumps({k:dict(run_dir=v['run_dir']) for k,v in specs.items()},indent=2)+'\n')
print('PASS recorded alignment, crossing, missing bridge, mismatched IDs and telemetry gaps')
