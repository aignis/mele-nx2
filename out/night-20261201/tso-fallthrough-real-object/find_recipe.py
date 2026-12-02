from pathlib import Path
import json
R=Path('/home/icasula/e2-t1214-profiler/out/t1214')
for n in ['corpus-manifest.json','corpus-source-proof.json','base84-archive-provenance.json']:
 p=R/n;d=json.loads(p.read_text());print(n, str(d)[:2000])
for p in R.glob('*.log'):
 if p.stat().st_size>1000000:continue
 lines=[l for l in p.read_text(errors='replace').splitlines() if 'code_125' in l or ('clang' in l and ('target' in l or 'march' in l))]
 if lines:print(p.name,lines[:4])
