from pathlib import Path
import subprocess,json,shutil,hashlib,tempfile,sys
P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-cancel-stop');B=P.parent/'130-graphics-stop';W=Path(__file__).resolve().parent;O=P/'objects';O.mkdir(exist_ok=True)
if '--prepared' not in sys.argv:subprocess.run(['python3',str(W/'prepare.py')],check=True)
j=json.loads((B/'receipt.json').read_text());ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt={'task':'T1543 (cancelacion de esperas PM4)','base_archive':str(B/'libshadps4_videocore_sw2.a'),'base_sha256':h(B/'libshadps4_videocore_sw2.a'),'objects':[],'game_on':'BLOCKED'}
previous=json.loads((P/'receipt.json').read_text()) if '--backend-only' in sys.argv else None
for o in j['objects']:
 m=o['member']
 if 'scheduler' in m:continue
 if previous and m!='backend.cpp.o':
  receipt['objects'].append(next(e for e in previous['objects'] if e['member']==m));continue
 cmd=[x.replace(str(B/'source'),str(P/'source')) for x in o['command']]
 for opt,val in [('-o',str(O/m)),('-MF',str(O/(m+'.d')))]:cmd[cmd.index(opt)+1]=val
 offcmd=[x for x in cmd if x!='-DLIFT_GRAPHICS_SAFE_STOP=1'];offcmd[offcmd.index('-o')+1]=str(O/(m+'.off'))
 for mode,c in [('off',offcmd),('on',cmd)]:
  with (P/(m+'.'+mode+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True)
  if mode=='off':assert h(O/(m+'.off'))==o['baseline_sha256'],'OFF mismatch '+m
  print(m,mode,'PASS',flush=True)
 receipt['objects'].append({'member':m,'command':cmd,'sha256':h(O/m),'off_sha256':h(O/(m+'.off')),'off_matches127':True})
shutil.copy2(B/'libshadps4_videocore_sw2.a',P/'libshadps4_videocore_sw2.a');subprocess.run([ar,'r',str(P/'libshadps4_videocore_sw2.a')]+[str(O/o['member']) for o in receipt['objects']],check=True)
with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
 subprocess.run([ar,'x',str(B/'libshadps4_videocore_sw2.a')],cwd=a,check=True);subprocess.run([ar,'x',str(P/'libshadps4_videocore_sw2.a')],cwd=b,check=True)
 aa=Path(a);bb=Path(b);members=sorted(x.name for x in aa.iterdir());changed=[m for m in members if h(aa/m)!=h(bb/m)]
 assert set(changed)=={o['member'] for o in receipt['objects']}
 receipt.update({'changed_vs1537':changed,'unchanged_members':len(members)-len(changed),'archive_sha256':h(P/'libshadps4_videocore_sw2.a')})
(P/'receipt.json').write_text(json.dumps(receipt,indent=2));print('archive ready',flush=True)
