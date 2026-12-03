"""Package one R1 object substitution and generate a non-executed link recipe.
The original failed R1 inputs, driver and objects are never modified.
"""
from pathlib import Path
import json,subprocess,hashlib,shutil,shlex,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2641');B=O.parent/'t2611';n='src__video_core__amdgpu__liverpool.cpp.o';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';NM='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
identity=json.loads((B/'identity.json').read_text());oldarchive=B/'libvideocore-t2611.a';archive=O/'libvideocore-t2641.a';selected=identity['selected']['switch'];assert sha(oldarchive)==selected[str(oldarchive)]
for p,h in selected.items():assert sha(p)==h,p
nro=B/'F4-R1-ME1.nro';upload=json.loads((O.parent/'t2630/ftp.json').read_text());assert sha(nro)==upload['sha256']
shutil.copy2(oldarchive,archive);subprocess.run([AR,'r',str(archive),str(O/n)],check=True);subprocess.run([AR,'s',str(archive)],check=True)
members=subprocess.check_output([AR,'t',str(oldarchive)],text=True).splitlines();assert len(members)==187 and members==subprocess.check_output([AR,'t',str(archive)],text=True).splitlines();rows=[]
for name in members:
 old=hashlib.sha256(subprocess.check_output([AR,'p',str(oldarchive),name])).hexdigest();new=hashlib.sha256(subprocess.check_output([AR,'p',str(archive),name])).hexdigest();assert name==n or old==new,name
 if name==n:assert new==sha(O/n)
 rows.append(dict(member=name,original_sha256=old,new_sha256=new,replaced=name==n))
assert sum(x['original_sha256']!=x['new_sha256']for x in rows)==1
original_cmd=identity['commands']['switch'];cmd=[str(archive)if x==str(oldarchive)else x for x in original_cmd];cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
newselected=selected.copy();del newselected[str(oldarchive)];newselected[str(archive)]=sha(archive)
for old,new in zip(original_cmd,cmd):
 if old!=new:assert old==str(oldarchive)or old==original_cmd[original_cmd.index('-o')+1]or old.startswith('-Wl,-Map,'),(old,new)
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
env=json.loads((B.parent/'t2438-f4-switch/link-command.json').read_text())['env']
link=dict(task='T2641',status='RECIPE_ONLY_NOT_LINKED',commands={'switch':cmd},env=env,selected={'switch':newselected},original_identity=dict(path=str(B/'identity.json'),sha256=sha(B/'identity.json')),archive_replacement=dict(old=str(oldarchive),old_sha256=sha(oldarchive),new=str(archive),new_sha256=sha(archive),only_replaced_member=n),note='Isolated failed-R1 diagnosis: retain its original 0860cb73 driver; do not upgrade to V1 in this comparison. ELF/map outputs redirected only. No link executed.')
(O/'link-recipe.json').write_text(json.dumps(link,indent=2));(O/'archive.json').write_text(json.dumps(dict(members=rows),indent=2))
rec=json.loads((O/(n+'.receipt.json')).read_text());recipe=json.loads((O/'recipe.json').read_text());assert rec['sources'][0]['commit']==recipe['source_commit'];assert all(h['commit']==recipe['source_commit']for h in rec['headers']);assert any('texture_cache.h'in h['git_path']for h in rec['headers'])
assert str(B/'work/source')in rec['sources'][0]['local_path']
tls=[l for l in subprocess.check_output([NM,str(O/n)],text=True).splitlines()if 't400_scanned_images'in l];assert len(tls)==3,tls
# Candidate must retain the R1 layout headers, rather than borrowing the F4 control.
f4=json.loads((O.parent/'t2636/src__video_core__amdgpu__liverpool.cpp.o.receipt.json').read_text());f4headers={h['git_path']:h['sha256_before']for h in f4['headers']};layout=[h['git_path']for h in rec['headers']if h['git_path']in f4headers and h['sha256_before']!=f4headers[h['git_path']]];assert 'renderer/base133/base/video_core/texture_cache/texture_cache.h'in layout
r=dict(task='T2641',status='PASS_ONE_MEMBER_R1_DELTA_NO_LINK',source_commit=recipe['source_commit'],compile_recipe=dict(path=str(O/'recipe.json'),sha256=sha(O/'recipe.json')),scanner_identity=recipe['scanner_identity'],failed_R1=dict(nro=str(nro),sha256=sha(nro),upload_receipt=str(O.parent/'t2630/ftp.json')),object=dict(path=str(O/n),sha256=sha(O/n),receipt=str(O/(n+'.receipt.json')),receipt_sha256=sha(O/(n+'.receipt.json'))),archive=dict(path=str(archive),sha256=sha(archive),members=187,unchanged_members=186),link_recipe=dict(path=str(O/'link-recipe.json'),sha256=sha(O/'link-recipe.json')),tls_witness=tls,R1_layout_headers_different_from_F4=layout,unchanged_link_inputs=len(selected)-1,scope='Only Liverpool rebuilt from original R1 frozen sources using T2638 corrected recipe; original driver and every other selected input retained. No R3, no link, NRO or FTP.',utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
