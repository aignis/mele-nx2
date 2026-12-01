from pathlib import Path
import hashlib,json,subprocess,shutil,difflib,datetime
r=Path('/mnt/v/masseffect/me1-sw2');w=Path('/mnt/v/masseffect/wt-e1-native-compose');o=r/'out/cached-upload-on133';s=w/'scripts/t1694/sources'
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=o/'runtime-ui-source';d.mkdir(exist_ok=True)
for p in s.iterdir():shutil.copyfile(p,d/p.name)
assert h(s/'cached_ui.c')==json.loads((o/'overlay-recipe.json').read_text())['sha256']['ui-source/cached_ui.c']
# Inputs and E2 patch remain untouched; runtime delta uses the actual retained 133 source.
(o/'runtime-ui.patch').write_text(''.join(difflib.unified_diff((o/'runtime_lift.c.base').read_text().splitlines(True),(s/'runtime_lift.c').read_text().splitlines(True),fromfile='runtime_lift.c.base',tofile='runtime_lift.c')))
objects=[]
for n in ['runtime_lift','cached_ui','lift_overlay']:
 p=o/(n+'-ui.o');rec=o/(n+'-ui-receipt.json');j=json.loads(rec.read_text())
 assert h(p)==j['object']['sha256']
 objects.append({'member':n+'.o','operation':'add' if n=='cached_ui' else 'replace','path':str(p),'sha256':h(p),'bytes':p.stat().st_size,'receipt':str(rec),'receipt_sha256':h(rec),'source':str(d/(n+'.c')),'source_sha256':h(d/(n+'.c')),'compile_commit':j['sources'][0]['commit']})
rev=subprocess.check_output(['git','-C',str(r),'rev-parse','e1/t1694-cached-selector'],text=True).strip()
abi={}
for p in o.glob('src__video_core__*.o'):
 a=subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g',str(p)],capture_output=True,text=True);abi[p.name]=[x for x in a.stdout.splitlines() if 'me1_cached_' in x]
(o/'runtime-ui-renderer-symbols.json').write_text(json.dumps(abi,indent=2))
recipe={'task':'T1694 (selector cached arranque)','ready':True,'composition_ready':False,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'branch':'e1/t1694-cached-selector','delivery_branch':'entrega/1694-cached-selector','commit':rev,'base_commit':'397a90ed6231fc7f7e61787ab247d828ce6d0403','effective_runtime_base':str(o/'runtime_lift.c.base'),'effective_runtime_base_raw_sha256':h(o/'runtime_lift.c.base'),'effective_runtime_base_normalized_sha256':hashlib.sha256((o/'runtime_lift.c.base').read_text().encode()).hexdigest(),'source_selection_note':'runtime_lift.c.base is the retained effective 133 source; Git checkout runtime_lift.c at base commit contains unrelated PARTIAL hooks and was not used. Overlay is exactly base Git blob plus E2 overlay.patch.','overlay_recipe':str(o/'overlay-recipe.json'),'overlay_recipe_sha256':h(o/'overlay-recipe.json'),'overlay_patch_sha256':h(o/'overlay.patch'),'objects':objects,'tests':str(o/'runtime-ui-tests.json'),'runtime_delta':str(o/'runtime-ui.patch'),'integration':['Replace runtime_lift.o and lift_overlay.o only; add cached_ui.o.','Use exact 133 composition; no profile release, A/B or cached renderer mutations.','Require E3 definitions of me1_cached_configure and me1_cached_snapshot before linking; current renderer objects do not define either.','Perform final selected-object provenance, review and incremental ISA; no full provenance PASS.'],'behavior':['OFF process initial value; left/right and A per unchanged E2 selector','configure/freeze before guest arena and renderer initialization','confirmation buttons drained; applet shutdown aborts before guest','per-run session logger exists before selector; CACHED_CONFIG effective snapshot replayed after overlay logger initialization','late UI select rejected; renderer late configure rejection remains E3 responsibility'],'limits':['PARTIAL_DIAGNOSTIC: inherited source-to-object provenance not accredited','host controller and renderer configure mocks; no physical NRO test','E2 consoleInit/consoleExit selector retained unchanged; physical Vulkan initialization after selector unverified','current E3 objects use file option and lack shared renderer C ABI; integration pending','no NRO or FTP; retention holder untouched','no attribution to crash resolution']}
(o/'runtime-ui-recipe.json').write_text(json.dumps(recipe,indent=2));print('ready; composition awaits renderer ABI',rev)
