from pathlib import Path
import json,hashlib,subprocess,shutil,concurrent.futures
O=Path('/mnt/v/masseffect/me1-sw2/out/t1367-compose118');B=O.parent;C=O/'candidate-inputs';C.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
P=B/'t1354-candidate116-va-final';I=B/'t1357-sparse-incremental';F=B/'t1353-fatal-delta';G=B/'t1366-switch-guard-delta'
for stage in [P,I,G]:
 for n,v in json.loads((stage/'manifest.json').read_text()).items():assert sha(stage/n.replace(chr(92),'/'))==v['sha256'],n
for v in json.loads((F/'transfer-receipt.json').read_text())['files']:assert sha(F/v['path'])==v['sha256']
for st in [P,I,G]:
 shutil.copytree(st/'source',C/'source',dirs_exist_ok=True)
for name in ['blackbox116.h','vk_scheduler.cpp','vk_master_semaphore.cpp']:shutil.copy2(F/'delta-final/source'/name,C/'source'/name)
shutil.copytree(G,C/'guard-recipe',dirs_exist_ok=True);shutil.copytree(F,C/'fatal-recipe',dirs_exist_ok=True)
rows={v['member']:v for v in json.loads((P/'native-receipt.json').read_text())['objects']}
rows.update({v['member']:v for v in json.loads((I/'native-receipt.json').read_text())['objects']})
g=json.loads((G/'receipt.json').read_text())['object'];rows[g['member']]=g
for v in json.loads((F/'delta-final/compose-recipe.json').read_text())['objects']:rows[v['member']]=v
# One merged source directory heads every include list. Rebuild all14 source
# objects so transitive users of inline blackbox/VA headers cannot retain stale code.
def build(v):
 cmd=v['command'].copy();cmd.insert(1,'-I'+str(C/'source'));member=v['member']
 cmd[cmd.index('-c')+1]=str(C/'source'/Path(cmd[cmd.index('-c')+1]).name)
 cmd[cmd.index('-o')+1]=str(C/member)
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(C/(member+'.d'))
 else:cmd[1:1]=['-MD','-MF',str(C/(member+'.d'))]
 with (C/(member+'.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
 deps=(C/(member+'.d')).read_text()
 for h in ['blackbox116.h','va1354.h','sparse1357.h']:
  for word in deps.replace('\\\n',' ').split():
   if word.endswith('/'+h):assert word==str(C/'source'/h),(member,word)
 return dict(member=member,sha256=sha(C/member),command=cmd,dependencies_sha256=sha(C/(member+'.d')))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:built=list(pool.map(build,rows.values()))
(C/'native-receipt.json').write_text(json.dumps(dict(objects=built),indent=2))
shutil.copy2(B/'t1361-compose117/candidate-inputs/libshadps4_videocore_sw2.a',C/'libshadps4_videocore_sw2.a')
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'rD',str(C/'libshadps4_videocore_sw2.a')]+[str(C/v['member']) for v in built],check=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ranlib','-D',str(C/'libshadps4_videocore_sw2.a')],check=True)
shutil.copy2(P/'compose-recipe.json',C/'compose-recipe.json');shutil.copy2(P/'manifest.json',C/'manifest.json')
print('PASS merged14 rebuilt; all shared header dependency paths verified',flush=True)
