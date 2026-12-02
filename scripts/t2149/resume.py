"""T2153: resume only three consumers with accredited F2 include precedence."""
import pathlib, json, hashlib
O = pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2149-5219-walk')
R = O/'source'
recipe = json.loads((O/'recipe.json').read_text())
prefix = json.loads(pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2142-f2/recipe.json').read_text())['units'][0]['command']
old = '/mnt/v/masseffect/me1-sw2/out/t2142-f2/source'
includes = []
for arg in prefix:
    if arg.startswith('-I'+old) and arg.replace(old,str(R)) not in includes:
        includes.append(arg.replace(old,str(R)))
assert includes
remaining = {'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o', 'src__video_core__renderer_vulkan__vk_shader_hle.cpp.o', 'src__video_core__texture_cache__texture_cache.cpp.o'}
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
saved = []
for u in recipe['units']:
    if u['unit'] in remaining:
        u['command'][1:1] = includes
        continue
    target = O/u['unit']; rec = O/(u['unit']+'.receipt.json')
    receipt = json.loads(rec.read_text())
    assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
    source = pathlib.Path(u['command'][u['command'].index('-c')+1])
    saved.append(dict(member=u['unit'],path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),source=str(source),source_sha256=sha(source)))
assert len(saved)==3
recipe['units'] = [u for u in recipe['units'] if u['unit'] in remaining]
(O/'resume-recipe.json').write_text(json.dumps(recipe,indent=2))
p = pathlib.Path(__file__).resolve().parents[1]/'t2040/build.py'
s = p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page','t2149-5219-walk').replace('/tmp/me1-build/t2040','/tmp/me1-build/t2149').replace("task='T2040'","task='T2149'")
s = s.replace("(O/'recipe.json')", "(O/'resume-recipe.json')")
s = '\n'.join(line for line in s.splitlines() if not line.startswith("subprocess.run(['python3',str(R/'scripts/t2040/bank.py')"))
s = s.replace('rows=[]','rows=saved.copy()')
exec(compile(s,str(p),'exec'))
for name in remaining:
    deps = json.loads((O/(name+'.dependencies.json')).read_text())
    assert any('source/header-overlay/video_core/texture_cache/texture_cache.h' in p for p in deps), name
    if 'vk_rasterizer' in name:
        diagnostics = [h for p,h in deps.items() if p.endswith('/renderer_object_diagnostics.h')]
        assert len(diagnostics)==1 and diagnostics[0].startswith('b3e0d5ec'), diagnostics
print('PASS frozen overlays and diagnostics header SHA', flush=True)
