"""Read-only preparation: reuse T2068, inspect depfiles; never compile or link."""
import hashlib,json,pathlib,subprocess
R=pathlib.Path('/mnt/v/masseffect/me1-sw2'); W=R/'out/wt-e2-fixed'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pkg=read(W/'metadata/t2068/package.json'); recipe=read(W/'metadata/t2068/recipe.json')
header=R/'out/t2068-f2/source/renderer/base133/layers/01/t8_dirty_scanner.h'
rows=[]; excluded=[]
for u in recipe['units']:
    cmd=u['command']; dep=pathlib.Path(cmd[cmd.index('-MF')+1]); text=dep.read_text().replace('\\\n',' ')
    dependencies=text.split(':',1)[1].split()
    entry=dict(unit=u['unit'],depfile=str(dep),depfile_sha256=sha(dep))
    if any(pathlib.Path(x).name == 't8_dirty_scanner.h' for x in dependencies):
        entry.update(command=cmd,source=cmd[cmd.index('-c')+1],object=cmd[cmd.index('-o')+1],effective_header=next(x for x in dependencies if pathlib.Path(x).name == 't8_dirty_scanner.h'), needs_include_precedence_fix=str(header) not in dependencies); rows.append(entry)
    else: excluded.append(entry)
assert len(rows)==6 and len(excluded)==3
verified=W/'metadata/t2096/preprocess.json'
if verified.exists():
    proof=read(verified); selected=pathlib.Path(proof['selected_header'])
    assert sha(selected)==proof['header_sha256']==proof['git_blob_sha256']
    row=next(x for x in rows if 'liverpool' in x['unit'])
    row.update(command=proof['compile_command'],effective_header=str(selected),needs_include_precedence_fix=False,dependency_verification='metadata/t2096/preprocess.json')
thor=read(R/'out/t2048-thor-f1/manifest.json'); switch=read(R/'out/t2033-f1/link-command.json')
assert not any('libvideocore' in x for x in thor['link_command'])
assert sha(pathlib.Path(pkg['library']['path']))==pkg['library']['sha256']
f1=R/'out/t2033-f1/F1-runtime-ME1.nro'; assert sha(f1)=='f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264'
result=dict(task='T2094',status='PREPARED_NOT_COMPILED',integration_base=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','integration/me1'],text=True).strip(),awaiting='E3/T2093 accepted delta; integrate before freezing source snapshot',base_package='metadata/t2068/package.json',base_recipe='metadata/t2068/recipe.json',effective_header_git='renderer/base133/layers/01/t8_dirty_scanner.h',effective_header_sha256=sha(header),affected=rows,unaffected=excluded,
 reuse=dict(compile_driver='scripts/t2068/build.py',archive_driver='scripts/t2068/package.py',switch_link_command=switch['command'],switch_link_environment=switch['env'],thor_link_command=thor['link_command']),
 required_adaptations=[
 'Liverpool include precedence verified by T2096. Re-export accepted integration commit header into the dedicated include overlay after T2093 integration; update the overlay path in the captured command and reverify depfile before compilation.',
 'Freeze accepted integration commit with Git blob/header receipts. Rebase source/output/depfile paths in six captured commands; preserve T2068 overlay precedence and all accumulated 2.1/2.2/#5240 sources.',
 'Do not run hardcoded T2068 prepare/build/package unchanged: they overwrite the conserved package and package.py starts from F1. Parameterize the existing recipe/driver; replace six members in the T2068 accumulated library, verify all other members by hash. Keep the separately packaged lift_videocore_bridge.o.',
 'Reuse T2033 clean Switch link command/env with T2068 runtime bridge and updated accumulated library substitutions; assign fresh final output/map paths. Preserve existing stubs unless the accepted delta requires otherwise. No partial NRO now.',
 'Reuse check_nro, ISA and required bank gates at composition time; inherited provenance remains incomplete.'
 ],thor=dict(compatible_directly=False,compiler=thor['link_command'][0],renderer_library_present=False,
 incompatibilities=['Switch archive uses devkitA64/libnx Switch ABI and cannot be substituted into the aarch64-linux-gnu Thor link.', 'Current Thor has no libvideocore/backend renderer input; SubmitFlip measurements alone cannot exercise renderer 2.4.'],
 prerequisites=['A separately supported Linux renderer backend/bridge and Vulkan/platform dependencies, compiled from the same cumulative source snapshot; no such input in T2048 manifest.', 'Validate actual renderer execution and equivalent dirty-scanner transitions before a renderer THOR-2 comparison; keep current CPU Thor results separate.']),
 preserved=dict(f1_sha256=sha(f1),f2_library_sha256=sha(pathlib.Path(pkg['library']['path'])),issue_5112_ready=False),compiled=False,linked=False,thor_occupied=False)
p=W/'metadata/t2094/preparation.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(result,indent=2)+'\n')
print('PREPARED',len(rows),'affected;',len(excluded),'unaffected; F1/F2 hashes verified; Thor renderer absent')


