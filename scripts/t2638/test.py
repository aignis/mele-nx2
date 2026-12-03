"""Validate corrected F4 Liverpool and exercise candidate recipe patch invariants."""
from pathlib import Path
import json,hashlib,subprocess,sys
from patch_recipe import patch
O=Path('/mnt/v/masseffect/me1-sw2/out/t2638');B=O.parent/'t2636';n='src__video_core__amdgpu__liverpool.cpp.o';old=B/'originals'/n;new=O/n
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ns={};exec((B/'compare.py').read_text(encoding='utf-8-sig').split('recipe=json.loads')[0],ns);a,ar,asy=ns['elf'](old);b,br,bsy=ns['elf'](new)
key=lambda sections:{s['key']:s for s in sections};am=key(a);bm=key(b)
changed=[k for k in sorted(set(am)|set(bm))if k not in am or k not in bm or any(am[k][f]!=bm[k][f]for f in ['data','type','flags','size','alignment'])]
code=[k for k in changed if (am.get(k)or bm[k])['flags']&4];relocs=[k for k in sorted(set(ar)|set(br))if ar.get(k)!=br.get(k)];tls=[s for s in asy if 't400_scanned_images' in s[0]]
assert not code,code;assert not relocs,relocs;assert all(s in bsy for s in tls)and len(tls)==3,tls
# Stronger than code/relocation/TLS equality: require complete object equality.
assert sha(old)==sha(new),(sha(old),sha(new),changed)
patches=[]
for task in ['t2611','t2632']:
 original=O.parent/task/'recipe.json';recipe=json.loads(original.read_text());patched=patch(recipe)
 for x,y in zip(recipe['units'],patched['units']):
  if x['unit']==n:
   xc=x['command'].copy();yc=y['command'][2:len(x['command'])+1]
   for flag in ['-o','-MF']:xc[xc.index(flag)+1]=yc[yc.index(flag)+1]
   assert yc==xc[1:]
  else:assert x==y
 path=O/(task+'-corrected-recipe.json');path.write_text(json.dumps(patched,indent=2));patches.append(dict(original=str(original),original_sha256=sha(original),patched=str(path),patched_sha256=sha(path),units=len(recipe['units']),only_Liverpool_changed=True))
# Verify run.py executed the same patch operation supplied to E2 (apart from outputs).
r=json.loads((O/'recipe.json').read_text());baseline=json.loads((B/'recipe.json').read_text());expected=next(u for u in patch(baseline)['units']if u['unit']==n)['command'];actual=r['units'][0]['command'];
for flag in ['-o','-MF']:expected[expected.index(flag)+1]=actual[actual.index(flag)+1]
assert expected==actual
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';witness={label:[l for l in subprocess.check_output([nm,str(p)],text=True).splitlines()if 't400_scanned_images'in l]for label,p in [('original',old),('corrected',new)]};assert witness['original']==witness['corrected']
r=dict(task='T2638',status='PASS_BYTE_IDENTICAL_F4_LIVERPOOL',original=dict(path=str(old),sha256=sha(old)),corrected=dict(path=str(new),sha256=sha(new)),changed_sections=changed,code_identical=True,symbolic_relocations_identical=True,symbols_identical=asy==bsy,TLS_identical=True,nm_witness=witness,patches=patches,scanner_identity=json.loads((O/'scanner-identity.json').read_text()),compiler_receipt=dict(path=str(O/(n+'.receipt.json')),sha256=sha(O/(n+'.receipt.json'))),conclusion='Only historical scanner include selection is needed to restore ProcessGraphics/TLS; __FILE__ maps also restore diagnostic spellings and complete byte equality. Five other T2636 objects differ only in diagnostics/relocations as documented there. Candidate NROs were not rebuilt or validated.')
prior=json.loads((B/'comparison.json').read_text());r['remaining_diagnostic_differences']=[dict(member=x['member'],code_identical=x['code_identical'],changed_alloc_sections=x['changed_alloc_sections'],strings_diff=dict(path=str(B/'comparison'/(x['member']+'.strings.diff')),sha256=sha(B/'comparison'/(x['member']+'.strings.diff'))),detail=(B/'comparison'/(x['member']+'.strings.diff')).read_text())for x in prior['objects']if not x['byte_identical']and x['member']!=n]
r['E2_instructions']=['Use t2611-corrected-recipe.json for R1 or t2632-corrected-recipe.json for R3; compile only its Liverpool entry into its redirected new output.','Never insert this F4 control object into R1/R3: candidate layouts must be compiled from their own frozen sources.','Keep candidate header-overlay and other include paths: prepend only out/t2638/f4-include containing the single hash-verified scanner, not the whole historical fallback tree.','For compiler provenance, track the isolated scanner as generated_sources plus scanner-identity.json: it comes from e982ad08, while the other frozen headers retain the candidate commit. Verify scanner before/after hashes.','Preserve all original candidate objects and recipes. Relink, ISA, review, check_nro and physical validation remain outside this task.']
r['decision_809_limit']='The newer detector source is preserved. Original F4 Liverpool used the historical scanner; this correction restores that actual selection for this consumer only and makes no claim about detector coverage elsewhere.'
(O/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
