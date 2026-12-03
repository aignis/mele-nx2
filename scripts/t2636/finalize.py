"""Bind eleven compiler receipts/comparisons and explain the scope and limits."""
from pathlib import Path
import json,hashlib,datetime,shutil,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/t2636');repo=Path('/mnt/v/masseffect/me1-sw2');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((O/'comparison.json').read_text());assert c['complete'] and len(c['objects'])==11
f4_identity=O.parent/'t2438-f4-switch/identity.json';selected=json.loads(f4_identity.read_text())['selected']['switch'];assert selected[c['baseline_archive']['path']]==c['baseline_archive']['sha256']
rows=[]
for row in c['objects']:
 n=row['member'];before=json.loads((O.parent/'t2611'/(n+'.dependencies.json')).read_text());now=json.loads((O/(n+'.dependencies.json')).read_text());external={p:h for p,h in now.items() if not p.startswith(str(O/'work/source'))};mismatched=[dict(path=p,old_sha256=before[p],new_sha256=h) for p,h in external.items() if p in before and before[p]!=h];new=[p for p in external if p not in before]
 assert not mismatched and not new,(n,mismatched,new)
 current=json.loads((O/(n+'.receipt.json')).read_text());previous=json.loads((O.parent/'t2611'/(n+'.receipt.json')).read_text());assert current['toolchain']==previous['toolchain']
 rows.append(dict(member=n,compiler_receipt=dict(path=str(O/(n+'.receipt.json')),sha256=sha(O/(n+'.receipt.json'))),toolchain_identical_T2611=True,external_common_count=len(external)-len(new),external_mismatches=mismatched,external_not_in_T2611=new))
strings={p.name:p.read_text() for p in (O/'comparison').glob('*.strings.diff')}
(O/'diagnostic-strings.json').write_text(json.dumps(strings,indent=2))
conclusion=[
 'The T2611 eleven-consumer recipe does NOT reproduce the original F4 objects without R1/R3: see eleven hashes, code sections and symbolic relocations.',
 'Five byte-identical objects: backend, rasterizer, shader_hle, texture_cache and tile_manager. Liverpool is the only object with changed executable sections; five other objects change diagnostic path strings and relocations, not code bytes.',
 'Liverpool ProcessGraphics changes machine code and the original .text.__tls_init initializer for VideoCore::t400_scanned_images disappears. This proves a baseline rebuild delta beyond R1/R3 and beyond non-loaded metadata.',
 'Diagnostic string path changes are recorded separately and do not by themselves prove functional regressions. Allocated string changes and relocation adjustments are conservatively retained as runtime-relevant.',
 'R1 therefore cannot be described as original F4 plus only R1 at object level. This does not prove that the rebuild differences cause its observed graphical failure; a plain rebuilt F4 physical control would distinguish that hypothesis.',
 'T2632 shares five byte-equivalent recipes with T2611; Liverpool is shared, so the baseline-rebuild confound also applies to R3 composition. Six R3-only consumers have NOT been compiled by this task.',
 'No NRO, link, FTP or renderer edits performed. V1 driver reference is unchanged and outside this object-only test.',
 'Original F4 archive is verified against its F4 selected-input identity and T2611 archive manifest, conserved unchanged. Its historical source-to-object provenance is inherited, not newly proved.'
]
r=dict(task='T2636',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_commit=c['source_commit'],baseline=c['baseline_archive'],F4_selected_input_identity=dict(path=str(f4_identity),sha256=sha(f4_identity)),comparison=dict(path=str(O/'comparison.json'),sha256=sha(O/'comparison.json'),summary=c['summary']),compile_results=dict(path=str(O/'objects.json'),sha256=sha(O/'objects.json')),source_identity=dict(path=str(O/'source-identity.json'),sha256=sha(O/'source-identity.json')),recipe=dict(path=str(O/'recipe.json'),sha256=sha(O/'recipe.json')),receipts=rows,conclusions=conclusion,status='DONE_ELEVEN_COMPARISONS_BASELINE_NOT_REPRODUCIBLE',r3_scope=c['r3_scope'],free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
(O/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(summary=c['summary'],conclusions=conclusion),indent=2))
