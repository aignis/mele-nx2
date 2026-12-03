"""Publish completed eight-pair outcome with immutable evidence, never integrate."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2806');M=W/'metadata/tasks/T2806'
subprocess.run([sys.executable,str(W/'scripts/t2806/evaluate.py'),str(O)],check=True)
x=json.loads((O/'evaluation.json').read_text());assert any('T2809' in v for v in x['limits']);m=x['metrics']['principal'];assert len(x['windows'])==16
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','branch','--show-current'],cwd=W,text=True).strip()=='e1/t2806-nzcv-spill'
assert subprocess.check_output(['git','diff','c9a6b8f0','--','runtime/switch/source/sw_trampoline.S','scripts/gen_fast_trampoline.py'],cwd=W,text=True)==''
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';processes=subprocess.check_output([adb,'-s','ff1a3e43','shell',"ps -A | grep -E 'lift-host|pad-input|pad-absent|simpleperf' || true"],text=True);assert not processes.strip()
receipt=dict(task='T2806',status='COMPLETE_8_PAIRS',source_commit='c9a6b8f097e9208f171d79f2685d7c56bba38491',source_base='be534629f915d8913af469c56ee72c2ab6414f63',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),metrics=x['metrics'],optimization_accepted=False,interpretation='No automatic integration; assess paired CI and within-mode variation; no FPS or physical GPU/CP claim',limits=x['limits'],evidence={n:sha(O/n) for n in ['evaluation.json','correctness.json','approval.json','baseline-equivalence.json','baseline-native.receipt.json','baseline-switch.receipt.json','candidate-native.receipt.json','candidate-switch.receipt.json','on/receipt.json','on/thor-manifest.json','off/thor-manifest.json']},runs=x['evidence'],disk={k:__import__('shutil').disk_usage(k+':/').free for k in ['C','V']})
(M/'result.json').write_text(json.dumps(receipt,indent=2)+'\n')
subprocess.run(['git','add','metadata/tasks/T2806/result.json'],cwd=W,check=True);subprocess.run(['git','commit','-m','profile: close eight-pair NZCV bridge measurement (T2806)'],cwd=W,check=True)
subprocess.run(['git','push','origin','HEAD:refs/heads/e1/t2806-nzcv-spill','HEAD:refs/heads/entrega/2806-nzcv-spill'],cwd=W,check=True)
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/e1/t2806-nzcv-spill','refs/heads/entrega/2806-nzcv-spill'],cwd=W,text=True);commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();assert len(remote.strip().splitlines())==2 and all(r.split()[0]==commit for r in remote.splitlines());(O/'final-remote.json').write_text(json.dumps(dict(commit=commit,remote=remote,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2));print('PUBLISHED',commit,flush=True)
