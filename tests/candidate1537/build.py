from pathlib import Path
import json,subprocess,hashlib,shutil,sys,tempfile
W=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-stop');S=P/'source';B=Path('/home/icasula/e2-t1404-merged');O=P/'objects';O.mkdir(exist_ok=True)
subprocess.run(['python3',str(W/'prepare.py')],check=True)
A=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a');AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
h=lambda b:hashlib.sha256(b).hexdigest()
merged=json.loads((B/'merged-receipt.json').read_text())['objects']
terminal=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/receipt.json').read_text())['objects']
legacy=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1315-candidate115/native-receipt.json').read_text())['objects']
entries=[next(o for o in merged if o['member']=='backend.cpp.o'),next(o for o in terminal if o['member']=='src__video_core__renderer_vulkan__vk_scheduler.cpp.o')]+[next(o for o in legacy if 'liverpool' in o['member'])]
receipt={'base_archive':str(A),'base_sha256':h(A.read_bytes()),'objects':[],'on_game':'BLOCKED','default':'OFF'}
previous=json.loads((P/'receipt.json').read_text()) if '--backend-only' in sys.argv else None
for entry in entries:
 m=entry['member']
 if previous and m!='backend.cpp.o':
  receipt['objects'].append(next(o for o in previous['objects'] if o['member']==m));continue
 cmd=entry['command'][:];ref=O/(m+'.reference');original_source=Path(cmd[cmd.index('-c')+1]);original=original_source.read_bytes()
 name='backend.cpp' if m=='backend.cpp.o' else ('liverpool.cpp' if 'liverpool' in m else 'vk_scheduler.cpp')
 assert original==((Path('/home/icasula/e3-t1445-terminal-v2/source') if name=='vk_scheduler.cpp' else B/'source')/name).read_bytes(), 'baseline source differs '+name
 for opt,val in [('-o',str(ref)),('-MF',str(ref)+'.d')]:cmd[cmd.index(opt)+1]=val
 effective=subprocess.check_output([AR,'p',str(A),m])
 if not ref.exists() or ref.read_bytes()!=effective:
  with (P/(m+'.reference.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 assert ref.read_bytes()==effective,'baseline bytes '+m
 print(m,'exact baseline',flush=True)
 # OFF with the full source/header overlay must remain byte-identical.
 off=O/(m+'.off');cmd.insert(1,'-I'+str(S));cmd[cmd.index('-c')+1]=str(S/name);cmd[cmd.index('-o')+1]=str(off)
 with (P/(m+'.off.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 assert off.read_bytes()==effective,'OFF differs '+m
 on=O/m;cmd[cmd.index('-o')+1]=str(on);cmd.insert(1,'-DLIFT_GRAPHICS_SAFE_STOP=1')
 with (P/(m+'.on.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
 receipt['objects'].append({'member':m,'command':cmd,'baseline_sha256':h(effective),'off_byte_identical':True,'on_sha256':h(on.read_bytes())})
 print(m,'OFF exact / ON compiled',flush=True)
shutil.copy2(A,P/A.name);subprocess.run([AR,'r',str(P/A.name)]+[str(O/e['member']) for e in entries],check=True)
with tempfile.TemporaryDirectory(prefix='t1537-ref-') as ra,tempfile.TemporaryDirectory(prefix='t1537-new-') as rb:
 ra=Path(ra);rb=Path(rb)
 subprocess.run([AR,'x',str(A)],cwd=ra,check=True);subprocess.run([AR,'x',str(P/A.name)],cwd=rb,check=True)
 members=sorted(p.name for p in ra.iterdir());assert members==sorted(p.name for p in rb.iterdir())
 changed=[m for m in members if h((ra/m).read_bytes())!=h((rb/m).read_bytes())]
assert set(changed)=={e['member'] for e in entries};receipt['changed_members']=changed;receipt['unchanged_members']=len(members)-len(changed);receipt['archive_sha256']=h((P/A.name).read_bytes())
(P/'receipt.json').write_text(json.dumps(receipt,indent=2));print('archive ready',flush=True)
