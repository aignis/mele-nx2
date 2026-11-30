from pathlib import Path
import subprocess,shutil,json
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1446/tests/continuity';O.mkdir(parents=True,exist_ok=True)
results=[]
for platform,cc,prefix in [('host','gcc',[]),('qemu','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu'])]:
 exe=O/platform;cmd=[cc,'-std=gnu11','-g','-O2','-pthread','-I'+str(R/'runtime/switch/source'),str(T/'session_continuity.c'),str(R/'runtime/switch/source/lift_terminal_record.c'),str(R/'runtime/switch/source/lift_session.c'),'-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert not p.returncode,p.stderr
 root=O/(platform+'-runs')
 if root.exists():shutil.rmtree(root)
 root.mkdir();p=subprocess.run([*prefix,str(exe),str(root)],capture_output=True,text=True,timeout=30);(O/(platform+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stdout+p.stderr
 telemetry=next(root.rglob('t8-telemetry.log'));terminal=next(root.rglob('terminal.log'));text=terminal.read_text();assert 'PROFILE_TRUNCATED' in telemetry.read_text();assert 'AUDIO_AFTER_PROFILE_TRUNCATED' in telemetry.read_text();assert terminal.stat().st_size>256*1024 and 'continuity_complete' in text and text.count('event=heartbeat ')>=2
 results.append({'platform':platform,'profile_bytes':telemetry.stat().st_size,'terminal_bytes':terminal.stat().st_size,'heartbeat_records':text.count('event=heartbeat '),'status':'PASS'});print(platform,'REAL PROFILE truncation + continued audio + uncapped terminal heartbeat PASS')
(O/'result.json').write_text(json.dumps(results,indent=2))
