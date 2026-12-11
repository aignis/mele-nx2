"""Local-only bank: preserved configs -> actual runtime init -> actual FIOS transform.
No device access. Coalesced fixture is synthetic; render targets remain unverified.
Run with wsl -d Ubuntu -- python3 <Linux path to this script>.
"""
from pathlib import Path
import subprocess,hashlib,json,shutil,struct,os
W=Path(__file__).resolve().parents[2];T=W/'scripts/t2510';O=Path('/mnt/v/masseffect/me1-sw2/out/t2510');B=Path('/tmp/me1-build/t2510');B.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
S=W/'runtime/switch/source';src=S/'sw_libc_shims125.c';text=src.read_text();start=text.index('extern unsigned lift_overlay_resolution_mode');end=text.index('/* size of a file (table or host)',start);excerpt=text[start:end]
(B/'resolution_excerpt.h').write_text('#include "lift_resolution_config.h"\n'+excerpt)
# UE3 serialization with the full required 17-file envelope and all six profile fields.
u=lambda n:struct.pack('<I',n)
def string(s):
 b=s.encode()+b'\0';return u(len(b))+b
def section(name,fields):return string(name)+u(len(fields))+b''.join(string(k)+string(v) for k,v in fields)
fixture=u(17)+string('..\\..\\BIOGame\\Config\\Orbis-BIOEngine.ini')+u(2)+section('SystemSettings',[('ResX','1920'),('ResY','1080'),('ScreenPercentage','100.000000')])+section('DynamicResolution',[('Enabled','TRUE'),('UseFixedScale','FALSE'),('FixedScreenPercentage','66.66')])+b''.join(string('other'+str(i))+u(0) for i in range(16))
(B/'coalesced.bin').write_bytes(fixture)
P=Path('/mnt/v/masseffect/me1-sw2/out/t2505/config-read/files');primary=P/'0/overlay.cfg';backup=P/'1/overlay.cfg.bak'
assert sha(primary)=='123a73e8fbf2e7abf2e04ea92ddff8ad4072eb56262ae395c27fa3bbc98c5b13'
assert sha(backup)=='2e967a6358630ad0eda49639db4180e2bb0a3df0e2622c497a388c290c67b616'
for dest,p in [('primary.cfg',primary),('backup.cfg',backup),('fallback.cfg.bak',backup)]:shutil.copyfile(p,B/dest)
(B/'fallback.cfg').write_text('invalid\n')
cmd=['gcc','-D_GNU_SOURCE','-D__SWITCH__','-DLIFT_RUNTIME_TRACE=0','-std=c11','-O1','-g','-ffunction-sections','-fdata-sections','-I'+str(T),'-I'+str(S),'-I'+str(W/'runtime/bare'),'-I'+str(B),str(T/'bank.c'),str(S/'lift_overlay.c'),'-Wl,--gc-sections','-o',str(B/'bank')]
subprocess.run(cmd,check=True)
for mode,p in [('Original',primary),('fixed720',backup)]:
 cfg=B/'sdmc:/me1/overlay.cfg';cfg.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,cfg)
 with (O/(mode+'.log')).open('w') as f:subprocess.run([str(B/'bank'),mode],cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
effective=(B/'effective.bin').read_bytes()
assert string('UseFixedScale')+string('TRUE') in effective
assert string('FixedScreenPercentage')+string('66.67') in effective
assert string('ResX')+string('1920') in effective and string('ResY')+string('1080') in effective
shutil.copyfile(B/'effective.bin',O/'effective.bin')
# Restorable canonical profiles are prepared locally only.
for mode,value in [('Original',0),('fixed720',1)]: (O/(mode+'.cfg')).write_text(f'hud=1\napm=0\nfps=60\nrefresh_ms=1000\nresolution={value}\n')
receipt=dict(status='PASS_LOCAL_LOAD_BOOT_FIOS_TRANSFORM',physical='PENDING',targets_verified=False,source_sha256={str(p.relative_to(W)):sha(p) for p in [S/'lift_overlay.c',S/'lift_overlay.h',src,W/'runtime/bare/lift_resolution_config.h',T/'bank.c',T/'switch.h',Path(__file__)]},primary_sha256=sha(primary),backup_sha256=sha(backup),excerpt_sha256=hashlib.sha256(excerpt.encode()).hexdigest(),fixture_sha256=sha(B/'coalesced.bin'),effective_sha256=sha(O/'effective.bin'),command=cmd,contract='Optional terminal instrumentation=0/1 is legacy deployment metadata only; unknown/duplicate keys rejected; canonical saves omit metadata.',checks=['both preserved files loaded','invalid primary recovers real backup','unknown/invalid/duplicate fields rejected atomically','legacy config supported','actual Switch runtime init selects Original/fixed720','actual FIOS transform status and output observed','independent serialized value assertions','Original bypasses transformation'],limits=['Linux filesystem and platform service stubs; no Horizon/device validation','Synthetic Coalesced fixture; no real game archive or guest delivery instantiated','effective fixed720 configuration in bank is not a measured 1280x720 render target','No SD writes or NRO composition'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['status'])
