"""Reproduce coverage failure without changing the predeclared acceptance rule."""
from pathlib import Path
import importlib.util,json,sys
W=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('extract',W/'scripts/t2677/extract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
root=Path(sys.argv[1]);p=next((root/'out/t2680/collection').rglob('t8-telemetry.log'));r=m.analyze(dict(run_dir=str(p.parent)));w=r['windows'][1]
assert abs(w['seconds']-10.769)<1e-8
assert not w['sequence_or_time_gaps'] and len(w['boundary_discarded'])==2
assert not r['eligible'] and any('coverage' in x for x in r['reasons'])
assert abs(sum(b['overlap_seconds'] for b in w['boundary_discarded'])+w['seconds']-20)<1e-8
lines=[]
for n,line in enumerate(p.read_text().splitlines(),1):
 if any('SAMPLER seq='+str(seq)+' ' in line for seq in range(34,39)):
  import re
  lines.append(dict(line=n,fields={k:v for k,v in re.findall(r'(\w+)=([^ ]+)',line) if k in ('seq','frames','cpu_main_ms','cpu_cp_ms')},tick=int(re.search(r' tick=(\d+) SAMPLER',line).group(1))))
result=dict(task='T2681',telemetry=str(p),sha256=r['sha256'],anchor=r['anchor'],window=w,evidence_lines=lines,reasons=r['reasons'],cause='No missing telemetry. Two boundary intervals excluded whole; 13s minimum is retained complete-interval duration, not telemetry availability. With up to7s intervals a20s window guarantees only6s interior in the worst phase, not13s. This predeclared criterion may reject continuous data.',decision='Existing data suffice to diagnose and report interior costs, not to pass the unchanged13s acceptance gate. Partial boundary CPU/frame cannot be recovered exactly from aggregate interval counters; no prorating, interpolation, window shift or threshold relaxation.',extractor_fix='Expose boundary discards and sequence/time gaps separately; separate coverage from cadence failures. No change in eligible result or weighted metrics.')
out=root/'out/t2681/evidence.json';out.write_text(json.dumps(result,indent=2)+'\n');print('PASS: continuous seq34-38,10.769s retained+9.231s boundary overlap; rejection preserved; evidence',out)
