from pathlib import Path
import re,json,hashlib
b=Path('/home/icasula/e3-t171-bank');rows=json.loads((b/'boots.json').read_text())
for row in rows:
 d=b/f"boot{row['boot']}";text=(d/'run.log').read_text(errors='replace')
 row.update(preloaded=int(re.search(r'Preloaded (\d+) pipelines',text)[1]),shader_compiles=len(re.findall(r'Compiling (?:cs|vs|fs|gs|hs|ds) shader',text)),graphics_compiles=text.count('Compiling graphics pipeline'),compute_compiles=text.count('Compiling compute pipeline'))
 for tag in ['T171_CACHE ','T171_FRAME ','T171_PRECOMPILE ']:
  row[tag.strip()]=[l for l in text.splitlines() if l.startswith(tag)]
 row['rgba_sha256']=hashlib.file_digest((d/'present-0.rgba').open('rb'),'sha256').hexdigest()
assert rows[0]['exe_sha256']==rows[1]['exe_sha256']
assert rows[0]['rgba_sha256']==rows[1]['rgba_sha256']
assert rows[1]['preloaded']>0
assert rows[1]['shader_compiles']==rows[1]['graphics_compiles']==rows[1]['compute_compiles']==0
print(json.dumps(rows,indent=2));(b/'comparison.json').write_text(json.dumps(rows,indent=2))
