"""Seal completed T2772 capture for T2795 without launching guest or sampling."""
from pathlib import Path
import json, hashlib, subprocess, datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2772');M=W/'metadata/tasks/T2795';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
x=json.loads((O/'residual.json').read_text());profile=json.loads((W/'metadata/tasks/T2772/profile.json').read_text())
assert json.loads((O/'supervisor.json').read_text())['state']=='COMPLETE'
assert x['total']==sum(c['samples'] for c in x['categories'].values())==9213
assert x['unknown_samples']==0 and 'Samples lost: 0.' in x['loss_report']
assert all(sha(O/n)==h for n,h in x['evidence'].items())
assert json.loads((O/'result.json').read_text())['failure'] is None
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
p=subprocess.run([adb,'-s','ff1a3e43','shell',"ps -A | grep -E 'lift-host|pad-input|pad-absent|simpleperf' || true"],capture_output=True,text=True,check=True);assert not p.stdout.strip()
r=dict(task='T2795',status='PASS_RESIDUAL_SELF_CPU',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),preparation_commit='5a2588e3b56dc99438ae089850c7708e7d6aa519',capture_root=str(O),identity=x['identity'],samples=x['total'],lost=0,unresolved=0,symbolized_percent=100,resolved_active_functions=profile['resolved_active_functions'],folded_local_label_rows=profile['folded_native_label_rows'],categories=x['categories'],next_lever=dict(scope='Bridge entry/context work, measured self CPU only',percent=14.25160099858895,symbols=['_recomp_call_shim','_recomp_indirect_call','_recomp_guest_context_v2'],rationale='Largest individually resolved native costs; lookup only 0.749%; no speedup claimed or optimization implemented'),classification_sources={'_recomp_call_shim':'runtime/switch/source/sw_trampoline.S:126','_recomp_indirect_call':'runtime/bare/dispatch_guest.S:214','_recomp_guest_context_v2':'runtime/bare/guest_context.S:16','host_shim_hit':'runtime/switch/source/lift_dispatch.c:210'},evidence={n:sha(O/n) for n in ['residual.json','selfcpu.perf','self-report.csv','capture.json','result.json','identity.json','snapshots.jsonl','perf.stderr','native-symbols.txt']},guest_absence=p.stdout,limits=x['limits'],disk=dict(C_free=__import__('shutil').disk_usage('C:/').free,V_free=__import__('shutil').disk_usage('V:/').free,VHDX_bytes=233356394496,WSL_available='752G'))
(M/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS: capture hashes, denominator, losses, symbol coverage, clean guest exit')
