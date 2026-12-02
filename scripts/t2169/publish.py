"""Verify exact sequence evidence, unchanged retirement and real Switch closure."""
import datetime,hashlib,json,pathlib,subprocess,shutil
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2169-periodic-submit');M=pathlib.Path('metadata/t2169');M.mkdir(parents=True,exist_ok=True)
local=lambda p:pathlib.Path(str(p).replace('/mnt/v/','V:/'))
sha=lambda p:hashlib.sha256(local(p).read_bytes()).hexdigest()
recipe=json.loads((O/'recipe.json').read_text());objects=json.loads((O/'objects.json').read_text());bank=json.loads((O/'bank/bank.json').read_text());archive=json.loads((O/'archive.json').read_text())
assert bank['status']=='PASS' and bank['cases']==1204
assert len(objects['objects'])==len(recipe['consumer_depfiles'])==4
for r in objects['objects']:
    assert sha(r['path'])==r['sha256'] and sha(r['receipt'])==r['receipt_sha256']
    rec=json.loads(local(r['receipt']).read_text())
    assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
    deps=json.loads((O/(r['member']+'.dependencies.json')).read_text())
    assert any('source/header-overlay/video_core/renderer_vulkan/vk_rasterizer.h' in p for p in deps)
    if 'vk_rasterizer' in r['member']:
        assert any(p.endswith('/source/renderer/base133/base/video_core/renderer_vulkan/submit_draw_config.h') for p in deps)
assert sha(archive['path'])==archive['sha256']
probe="import subprocess,json,hashlib;ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';a='/mnt/v/masseffect/me1-sw2/out/t2169-periodic-submit/libt2169-consumers.a';names=subprocess.check_output([ar,'t',a],text=True).splitlines();print(json.dumps({n:hashlib.sha256(subprocess.check_output([ar,'p',a,n])).hexdigest() for n in names}))"
members=json.loads(subprocess.check_output(['wsl','-d','Ubuntu','--','python3','-c',probe],text=True));assert members=={r['member']:r['sha256'] for r in objects['objects']}
base=recipe['base_commit'];source=recipe['source_commit']
preserved=['renderer/base133/layers/10/vk_scheduler.cpp','renderer/base133/base/video_core/renderer_vulkan/vk_scheduler.h','renderer/base133/layers/01/candidate115.h','renderer/base133/layers/01/t1285_snapshot.h','renderer/base133/layers/01/journal115.h']
for p in preserved:assert subprocess.check_output(['git','show',base+':'+p])==subprocess.check_output(['git','show',source+':'+p])
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2169-periodic-submit'],text=True).split()[0]
assert remote==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
v=dict(task='T2169',status='PASS_TARGETED_SEQUENCE_SAFETY_AND_SWITCH_CLOSURE',ready=True,branch='entrega/t2169-periodic-submit',base_commit=base,source_commit=source,remote=remote,upstream='8a66adabf74072e24162b098d7bfd3156b475393',bank=bank,objects=objects['objects'],archive=archive,archive_members=members,preserved_retirement_and_scheduler=preserved,adaptations=['Local Flush wrapper uses existing SubmitInfo path; algorithm otherwise literal upstream.', 'FlushPeriodically precedes both preparation scopes in all four entries on Switch/Linux, including rejected/HLE outcomes.', 'Per-game file adapter replaces absent upstream settings; const interval loaded and logged at construction; no hot change.'],configuration=dict(switch='sdmc:/switch/<serial>-submit-draw-interval.cfg',linux='./<serial>-submit-draw-interval.cfg',format='Unsigned decimal uint32, optional LF/CRLF; bounded file shorter than 32 bytes.',default=0,absent_or_malformed=0),limits=['Four real Switch consumer objects and scoped archive; no complete NRO link/global F2 PASS.', 'Fake scheduler/command outcomes in bank; real preparation headers and byte-identical retirement/scheduler sources.', 'No real DeviceLost injection, graphics readback, Switch2 correctness/performance measurement or Thor measurement.', 'No expansion of #5219/#5277; neither declared complete.', 'Rebuild overlapping consumers from integrated sources before linking.'],disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free=shutil.disk_usage('C:/').free,V_free=shutil.disk_usage('V:/').free,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True)))
(O/'verification.json').write_text(json.dumps(v,indent=2))
for name in ['verification.json','recipe.json','objects.json','archive.json','bank/bank.json']:shutil.copy2(O/name,M/pathlib.Path(name).name)
print(v['status'],len(objects['objects']),bank['cases'])
