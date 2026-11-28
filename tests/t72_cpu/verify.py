"""Independently reverse ABI3 and original-coordinate deletions, preserving71 hooks."""
from pathlib import Path
import sys,json,hashlib,re
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu/final'
sys.path.insert(0,str(r/'tests/t80'));from rewrite import OLD,NEW,PATTERN
from elf import sections
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=json.loads((o/'corpus.json').read_text());assert len(rows)==466
origins={str(k):{x['name']:x for x in json.loads(Path(p).read_text())} for k,p in {74:'/home/icasula/e1-t796-pf/out/t796/corpus-manifest.json',78:'/home/icasula/e1-t832-cfinv78/out/t832/final/corpus.json',79:'/home/icasula/e1-t837-dmb79/out/t837/final/corpus.json'}.items()}
counts={k:0 for k in origins};hooks=0;overlay=[];ctx=0
for row in rows:
 text=Path(row['input']).read_text();original=text
 if row['overlay']:
  assert sha(row['overlay'])==row['overlay_sha256']==sha(Path('/home/icasula/e3-t701-fixed720-consumer/out/t701/physical/corpus')/row['name']);text=Path(row['overlay']).read_text();overlay.append(row['name'])
 mapping={int(a):b for a,b in row['site_mapping'].items()} if row['overlay'] else None
 gone=set()
 for k,entries in origins.items():
  accredited=entries.get(row['name'],{}).get('deletions',[])
  wanted={n for a in accredited for n in (a['deleted_lines'] if k=='74' else [a['line']])}
  wanted={mapping[n] for n in wanted} if mapping else wanted
  actual=set(row['deletions'][k]);assert actual<=wanted
  if not mapping:assert actual==wanted
  assert not gone&actual;gone|=actual;counts[k]+=len(actual)
  if k=='79':
   for a in row['audits'][k]:assert a['cover_line'] not in gone and text.splitlines()[a['cover_line']-1].strip()=='dmb ish'
 expected=''.join(l for n,l in enumerate(text.splitlines(keepends=True),1) if n not in gone)
 candidate=Path(row['candidate_source']).read_text();restored=candidate.replace(NEW,OLD)
 for reg in ['x6','x7']:
  ctx+=candidate.count('    mov '+reg+', x18\n')
  restored=restored.replace('    mov '+reg+', x18\n',PATTERN.replace('mov x6','mov '+reg))
 assert restored==expected,row['name']
 assert candidate.count('    bl lift_fixed720_stub\n')==text.count('    bl lift_fixed720_stub\n')
 hooks+=candidate.count('    bl lift_fixed720_stub\n')
 for a,b in [('input','input_sha256'),('original_object','original_sha256'),('candidate_source','source_sha256'),('candidate','sha256')]:assert sha(row[a])==row[b]
 assert sections(Path(row['candidate']))['.me1.cpuabi']==NEW.encode()+b'\0'
assert sorted(overlay)==['code_241.s','code_341.s','code_377.s','code_390.s'] and hooks==15
report=dict(objects=466,overlays=overlay,hooks=hooks,deletions=counts,context_replacements=ctx,no_new_deletion_sites=True,overlaps=0,ABI3=True)
(o/'verify.json').write_text(json.dumps(report,indent=2));print(report)
