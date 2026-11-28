"""Read-only independent composition check: original coordinates and literal77 expansion."""
from pathlib import Path
import json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t80/final'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=json.loads((o/'corpus.json').read_text());assert len(rows)==466
origins={74:Path('/home/icasula/e1-t796-pf/out/t796/corpus-manifest.json'),78:Path('/home/icasula/e1-t832-cfinv78/out/t832/final/corpus.json'),79:Path('/home/icasula/e1-t837-dmb79/out/t837/final/corpus.json')}
origins={str(k):{x['name']:x for x in json.loads(p.read_text())} for k,p in origins.items()}
counts={k:0 for k in origins};ctx=0
for row in rows:
 original=Path(row['input']).read_text();lines=original.splitlines(keepends=True);gone=set()
 for k,entries in origins.items():
  a=entries.get(row['name'],{}).get('deletions',[])
  wanted={n for d in a for n in (d['deleted_lines'] if k=='74' else [d['line']])}
  assert wanted==set(row['deletions'][k]);assert not gone&wanted;gone|=wanted;counts[k]+=len(wanted)
  if k=='79':assert not any(d['cover_line'] in gone for d in a)
 union=''.join(s for i,s in enumerate(lines,1) if i not in gone)
 actual=Path(row['candidate_source']).read_text()
 ctx+=actual.count('    mov x6, x18\n')+actual.count('    mov x7, x18\n')
 for reg in ['x6','x7']:
  actual=actual.replace('    mov '+reg+', x18\n','    stp x16, x30, [sp, #-16]!\n    bl _recomp_guest_context_v2\n    mov '+reg+', x16\n    ldp x16, x30, [sp], #16\n')
 actual=actual.replace('ME1CPU3:X18_TLS_CACHE:', 'ME1CPU2:')
 assert actual==union,row['name']
 assert sha(row['input'])==row['input_sha256'] and sha(row['original_object'])==row['original_sha256']
 assert sha(row['candidate_source'])==row['source_sha256'] and sha(row['candidate'])==row['sha256']
assert counts=={'74':69534,'78':46654,'79':19036} and ctx==884430
for p,h in json.loads((o/'provenance.json').read_text()).items():assert sha(p)==h
report=dict(pass_=True,objects=466,lines_removed=counts,context=ctx,overlaps=0,no_new_deletions=True,permanent_unchanged=True)
(o/'verify.json').write_text(json.dumps(report,indent=2));print('VERIFY80_PASS',report)
