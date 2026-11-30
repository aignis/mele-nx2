"""Recover exact audio3d source revision already in effective84 reference commit."""
from pathlib import Path
import json,shutil,subprocess
from t1223_prepare import O,R,write,sha
from t1223_elf_compare import elf,compare
x=json.loads((O/'inputs.json').read_text());shutil.copy2(O/'inputs.json',O/'inputs-before-audio-recovery.json')
proof=[]
for name in ['lift_audio3d.cpp','lift_audio3d_upstream.h']:
 path='runtime/switch/source/'+name;dst=O/'snapshot/home/icasula/e2-t72-all-in-one'/path
 before=O/(name+'.prior');shutil.copy2(dst,before)
 cmd=['git','show',x['reference_commit']+':'+path];data=subprocess.check_output(cmd,cwd=R);dst.write_bytes(data)
 key='/home/icasula/e2-t72-all-in-one/'+path;x['files'][key]=dict(source=x['reference_commit']+':'+path,sha256=sha(dst),frozen=str(dst))
 proof.append(dict(path=path,before_sha256=sha(before),after_sha256=sha(dst),command=cmd))
row=next(r for r in x['objects'] if r['name']=='lift_audio3d.o');row['source_sha256']=sha(row['source']);write(O/'inputs.json',x)
shutil.copy2(O/'normal/lift_audio3d.o',O/'lift_audio3d.mismatch.o');dst=O/'audio-recovered.o'
args=row['base_arguments']+['-MF',str(dst)+'.d','-c',row['source'],'-o',str(dst)]
z=subprocess.run(args,cwd=O,capture_output=True,text=True);(O/'logs/audio-recovery.log').write_text(z.stdout+z.stderr);assert z.returncode==0
cmp=compare(elf(O/'originals/lift_audio3d.o'),elf(dst));write(O/'comparisons/lift_audio3d.recovered.json',cmp)
write(O/'audio-recovery.json',dict(recovery=proof,command=args,status=cmp['status']))
assert cmp['status']=='PASS_NORMALIZED'
shutil.copy2(dst,O/'normal/lift_audio3d.o')
r=json.loads((O/'normal-receipt.json').read_text());shutil.copy2(O/'normal-receipt.json',O/'normal-before-audio-recovery.json')
a=next(a for a in r['objects'] if a['name']=='lift_audio3d.o');a.update(status=cmp['status'],command=args,output_sha256=sha(dst),source_sha256=row['source_sha256'],recovery='audio-recovery.json')
r['status']='PASS_NORMALIZED' if all(a['status']=='PASS_NORMALIZED' for a in r['objects']) else 'BLOCKED';write(O/'normal-receipt.json',r);print(r['status'],len(r['objects']),flush=True)
