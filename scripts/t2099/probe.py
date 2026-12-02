"""Probe F2 effective TUs against the existing Linux backend/compiler inventory."""
import pathlib,subprocess,json,tarfile,io,shutil,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';B=pathlib.Path('/tmp/me1-build/t2099');O=R/'out/t2099-linux-f2';O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True);S=B/'source';S.mkdir(exist_ok=True)
commit='76d7206e063db2ff92281e498fdbdd98695cc086'
git=lambda *a:subprocess.check_output(['git','--git-dir='+str(R/'.git'),*a])
with tarfile.open(fileobj=io.BytesIO(git('archive',commit,'renderer','tests/t8b_native','tests/t27_submit','scripts/t8b_build_dirty_scanner.py','scripts/t27_build_test.py'))) as t:t.extractall(S,filter='data')
prior=json.loads((S/'tests/t27_submit/results/native-commands.json').read_text());cc=next(x['command'] for x in prior if '-c' in x['command']);flags=cc[:cc.index('-c')];flags=[x for x in flags if not (x.startswith('-I') and any(k in x for k in ['e3-t27','e3-t21']))]
base=S/'renderer/base133';overlay=B/'include'
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h']:
 p=overlay/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/'base'/gp,p)
flags[1:1]=['-I'+str(overlay),'-I'+str(base/'base'),'-I'+str(base/'layers/01'),'-I'+str(S/'renderer/switch_videocore/abi'),'-I'+str(S)]
oldlink=next(x for x in prior if '-c' not in x['command'] and any(str(a).endswith('native-replay') for a in x['command']));files=[x for x in oldlink['command'] if str(x).endswith(('.o','.a','.so'))];build=pathlib.Path('/home/icasula/e3-t5-f952-20261123/build');missing=[x for x in files if not (build/x).exists()]
recipe=json.loads((W/'metadata/t2098/recipe.json').read_text());results=[]
for u in recipe['units']:
 cmd0=u['command'];src=S/pathlib.Path(cmd0[cmd0.index('-c')+1]).relative_to('/mnt/v/masseffect/me1-sw2/out/t2098-f2/source');dep=O/(u['unit']+'.d');cmd=[*flags,'-fsyntax-only','-MD','-MF',str(dep),str(src)]
 p=subprocess.run(cmd,cwd=build,capture_output=True,text=True);log=O/(u['unit']+'.log');log.write_text(p.stdout+p.stderr)
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split() if dep.exists() else []
 selected=[x for x in deps if any(k in x for k in ['t8_dirty_scanner.h','amdgpu/liverpool.h','texture_cache/texture_cache.h','vk_rasterizer.h'])]
 results.append(dict(unit=u['unit'],source=str(src),source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),command=cmd,rc=p.returncode,log=str(log),diagnostic=p.stderr[-5000:],selected_headers=selected));print(u['unit'],p.returncode,flush=True)
 (O/'probe.json').write_text(json.dumps(dict(task='T2099',source_commit=commit,mode='Linux syntax-only; no link/run',missing_historical_link_inputs=missing,results=results,bank_2_4='metadata/t2098/reused-t2093-bank.json preserved, not repeated'),indent=2))
