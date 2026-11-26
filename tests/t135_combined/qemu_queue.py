from pathlib import Path
import json,time,subprocess,os,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t135/qemu-run';stable=0
while True:
 try:state=json.loads(Path('/home/icasula/qemu-bank.lock').read_text())
 except (OSError,ValueError):state={'owner':'unreadable'}
 p=subprocess.run(['pgrep','-x','qemu-aarch64-st'],capture_output=True,text=True);free=state.get('owner') is None and p.returncode==1 and (ROOT/'out/t135/static-ready.json').exists() and (ROOT/'out/t135/e3-release-confirmed.json').exists()
 (OUT/'queue-state.json').write_text(json.dumps(dict(status='WAITING_FOR_CONFIRMED_E3_HANDOVER' if not free else 'VERIFYING_FREE_WINDOW',owner=state,qemu_pids=p.stdout.split(),observed_unix=time.time()),indent=2))
 stable=stable+1 if free else 0
 if stable>=3:break
 time.sleep(5)
(OUT/'handover-from-e3.json').write_text(json.dumps(dict(previous=state,qemu_pids=[],stable_free_observations=stable,mechanism='E3 released metadata and actual QEMU absence, then validated runner takes nonblocking exclusive flock'),indent=2))
os.execv(sys.executable,[sys.executable,'-u','-B',str(ROOT/'tests/t135_combined/driver.py')])
