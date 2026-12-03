"""Rebuild the 64-case native/QEMU bank using exact excerpts of this fresh corpus."""
from pathlib import Path
import subprocess,json,hashlib,re,shutil,resource
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2328-af-variant';B=Path('/tmp/me1-build/t2328-qemu64');B.mkdir(exist_ok=False,parents=True);F=R/'out/127-cpu-jumptables/t1511/qemu';m=json.loads((O/'corpus-receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
arm=(F/'arm.S').read_text();proof=[]
for case,pc,end in [('case1','7e578','7e597'),('case2','7f07a','7f09a')]:
 marker='    // 0x'+pc+':';found=[]
 for row in m['rows']:
  # The entry lies in the same fixed input CFG function; locate from certified sources.
  p=Path(row.get('equivalent_new_source',row['source']));text=p.read_text()
  if marker in text:found.append((row,p,text))
 assert len(found)==1,(case,len(found))
 row,p,text=found[0];a=text.index(marker);stop='L_fn_0x7b330_loc_0x'+end+':';b=text.index(stop,a);body=text[a:b]
 x=arm.index(case+':\n')+len(case)+2;y=arm.index(stop,x);arm=arm[:x]+body+arm[y:]
 proof.append(dict(case=case,guest_start='0x'+pc,guest_stop='0x'+end,source=str(p),source_sha256=sha(p),source_compile_receipt_sha256=row['compile_receipt_sha256'],excerpt_sha256=hashlib.sha256(body.encode()).hexdigest()))
(B/'arm.S').write_text(arm)
for target,compiler,assembly in [('native','gcc',F/'native.S'),('arm','aarch64-linux-gnu-gcc',B/'arm.S')]:
 cmd=[compiler,'-O2',str(F/'test.c'),str(assembly),'-o',str(B/target)]
 if target=='native':cmd+=['-fPIE','-pie']
 else:cmd+=['-static','-fno-pie','-no-pie','-Wl,-Ttext-segment=0x1000000000']
 if target=='arm':cmd+=['-march=armv8.4-a+rcpc+flagm']
 subprocess.run(cmd,check=True,capture_output=True)
image=R/'out/t2213-f3-corpus/input-manifest.json';g=json.loads(image.read_text());image=Path(g['image']['path']);assert sha(image)==g['image']['sha256']
results=[]
for target,cmd in [('native',[str(B/'native')]),('arm',['qemu-aarch64-static','-cpu','max',str(B/'arm')])]:
 output=O/(target+'-fresh-qemu64-v2.bin');cmd += [str(image),str(output)]
 with (O/(target+'-fresh-qemu64-v2.log')).open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=90,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
 assert p.returncode==0,(target,p.returncode);results.append(dict(target=target,command=cmd,output_sha256=sha(output),binary_sha256=sha(B/target)))
assert results[0]['output_sha256']==results[1]['output_sha256'],results
(O/'qemu64.json').write_text(json.dumps(dict(task='T2328',status='PASS_FRESH_QEMU64',cases=64,results=results,excerpts=proof,driver_sha256=sha(F/'test.c'),native_assembly_sha256=sha(F/'native.S'),arm_assembly_sha256=sha(B/'arm.S'),scope='Exact fresh-corpus directed table-dispatch excerpts; compares guest GPRs/SIMD, branch targets and defined CF/ZF/SF/OF. Not whole-corpus equivalence, PF/AF completeness or Horizon/graphics.'),indent=2)+'\n');print('PASS_FRESH_QEMU64 exact new source excerpts vs native guest bytes')
