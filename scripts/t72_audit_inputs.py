from pathlib import Path
import hashlib,json,subprocess
r=Path(__file__).resolve().parents[1];o=r/'out/t72';lib=o/'library';tree=lib/'tree';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((lib/'receipt.json').read_text());checked={}
for name in receipt['rebuilt']:
 obj=lib/name;assert obj.exists()
 d=lib/(name+'.d');assert d.exists(),name
 for token in d.read_text().replace('\\\n',' ').split()[1:]:
  q=Path(token)
  if not q.is_file() or not q.is_relative_to(tree):continue
  rel=q.relative_to(tree)
  options=[r/'renderer/switch_videocore/include'/rel,r/'renderer/switch_videocore/diagnostics'/rel,r/'renderer/switch_videocore/nro32/src'/rel,r/'runtime/switch/source'/rel]
  source=next((x for x in options if x.is_file()),None)
  if source:assert h(source)==h(q),(name,str(rel));checked[str(rel)]=h(q)
original={x['name']:x['sha256'] for x in json.loads((r/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']}
overlay=json.loads((o/'corpus-overlay.json').read_text());assert len(overlay)==4
entries=(o/'switch-corpus.rsp').read_text().split();assert len(entries)==466
for entry in entries:
 q=Path(entry.strip('"'));assert h(q)==(overlay[q.name]['sha256'] if q.name in overlay else original[q.name]),str(q)
for n,v in original.items():
 # The sealed permanent objects remain unchanged, including replaced chunks.
 q=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1')/n
 if not q.exists():
  permanent=Path('/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp').read_text().split()
  q=next(Path(x.strip('"')) for x in permanent if Path(x.strip('"')).name==n)
 assert h(q)==v,str(q)
assert not subprocess.check_output(['git','diff','integration/me1','HEAD','--','renderer/switch_videocore/nro32/src/shader_recompiler'],cwd=r)
(o/'input-audit.json').write_text(json.dumps(dict(status='PASS',renderer_rebuilt=len(receipt['rebuilt']),repository_dependency_hashes=checked,guest_objects=466,isolated_chunks=4,permanent_corpus_unchanged=True,experimental_LDS=False),indent=2))
print('PASS renderer dependencies, 466 sealed hashes, four isolated chunks, no experimental LDS')
