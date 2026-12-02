"""Verify #5796 plus the authorized empty-query guard and four Switch objects."""
import datetime,hashlib,json,pathlib,subprocess,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2162-mapped-ranges');M=pathlib.Path('metadata/t2162');M.mkdir(parents=True,exist_ok=True)
local=lambda p:pathlib.Path(str(p).replace('/mnt/v/','V:/'))
sha=lambda p:hashlib.sha256(local(p).read_bytes()).hexdigest()
recipe=json.loads((O/'recipe.json').read_text());objects=json.loads((O/'objects.json').read_text());bank=json.loads((O/'bank/bank.json').read_text())
assert bank['status']=='PASS' and bank['queries']==19200 and not bank['zero_size_excluded']
assert len(objects['objects'])==len(recipe['consumer_depfiles'])==4
for r in objects['objects']:
    assert sha(r['path'])==r['sha256'] and sha(r['receipt'])==r['receipt_sha256']
    rec=json.loads(local(r['receipt']).read_text())
    assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
    deps=json.loads((O/(r['member']+'.dependencies.json')).read_text())
    assert any('source/header-overlay/video_core/renderer_vulkan/vk_rasterizer.h' in p for p in deps)
    if 'vk_rasterizer' in r['member']:
        h=[v for p,v in deps.items() if p.endswith('/renderer_object_diagnostics.h')]
        assert len(h)==1 and h[0].startswith('b3e0d5ec')
upstream='676ea577a6b4c783d1543991050b37ef86a75609';gp='renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
header=subprocess.check_output(['wsl','-d','Ubuntu','--','git','-C','/home/icasula/e3-t5-f952-20261123/upstream','show',upstream+':src/video_core/renderer_vulkan/vk_rasterizer.h'],text=True)
def method(s):
    a=s.index('    void ForEachMappedRangeInRange(');b=s.index('\n    }',a)+6
    return s[a:b]
guard='        // Preserve empty-query behavior: Boost ICL equal_range requires a nonempty interval.\n        if (size == 0) {\n            return;\n        }\n'
actual=(O/'source'/gp).read_text();assert actual.count(guard)==1
assert method(header)==method(actual.replace(guard,''))
changed=subprocess.check_output(['git','diff','--name-only',recipe['base_commit'],recipe['source_commit'],'--','renderer'],text=True).splitlines();assert changed==[gp]
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2162-mapped-ranges'],text=True).split()[0]
assert remote==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
v=dict(task='T2162',status='PASS_TARGETED_EQUIVALENCE_AND_SWITCH',ready=True,branch='entrega/t2162-mapped-ranges',base_commit=recipe['base_commit'],source_commit=recipe['source_commit'],remote=remote,upstream=upstream,adaptation='Authorized size==0 return without callbacks preserves previous contract; remainder of method identical to upstream.',delta=[gp],bank=bank,objects=objects['objects'],supersedes='metadata/t2162/partial.json',limits=['Targeted CPU equivalence and four Switch consumers only; no global F2 PASS.', 'No local callers found; no measured CPU or physical performance benefit.', 'No complete Linux renderer build, graphics readback, NRO or Switch2 comparison.', '#5219 remains partial and #5277 pending; neither changed or declared complete.'],disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True)))
v['recipe_adaptation']='Liverpool forced t8_guest_memory.h normalized to frozen layer02; external and frozen SHA256 identical a872a75b814d3313946e7f52de0e4c885a4375cf248635e3e9a5c319c879541b.'
v['limits'].append('Rebuild overlapping consumers from integrated sources before linking.')
(O/'verification.json').write_text(json.dumps(v,indent=2))
for name in ['verification.json','recipe.json','resume-recipe.json','objects.json','bank/bank.json']:shutil.copy2(O/name,M/pathlib.Path(name).name)
print(v['status'],len(objects['objects']),bank['queries'])
