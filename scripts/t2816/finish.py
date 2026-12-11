"""Seal corrected reference profile; aggregate complete native HLE entry/route/body symbols."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2814');P=O/'profile';M=W/'metadata/tasks/T2816'
x=json.loads((P/'residual.json').read_text());p=json.loads((M/'profile.json').read_text());assert x['unknown_samples']==0 and 'Samples lost: 0.' in x['loss_report'];assert json.loads((P/'result.json').read_text())['failure'] is None
sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest();assert all(sha(P/n)==h for n,h in x['evidence'].items())
wrapper_prefixes=('_recomp_call_shim','host_shim_hit','hle_dispatch','hle_resolve_route','me1_math_resolve','me1_math_dispatch')
wrapper=[r for r in x['ranking'] if r['symbol'].startswith(wrapper_prefixes)];wrapper_samples=sum(r['samples'] for r in wrapper)
old=json.loads((O.parent/'t2772/residual.json').read_text());old_wrapper=[r for r in old['ranking'] if r['symbol'].startswith(wrapper_prefixes)];old_count=sum(r['samples'] for r in old_wrapper)

x.update(task='T2816',status='PASS_CORRECTED_REFERENCE_PROFILE',complete_HLE_wrapper=dict(symbol_prefixes=wrapper_prefixes,samples=wrapper_samples,percent_all=100*wrapper_samples/x['total'],rows=wrapper,scope='Entry, shim, route resolution, dispatch body and math dispatch self samples; libc callees such as strncmp are not uniquely attributable without callchains'),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),validation=json.loads((O/'validation.json').read_text()),elf_gates=json.loads((O/'elf-gates.json').read_text()),T2806_metrics=json.loads((O.parent/'t2806/evaluation.json').read_text())['metrics'])
x['uncorrected_T2795_wrapper']=dict(samples=old_count,total=old['total'],percent_all=100*old_count/old['total'],scope='Same full-wrapper prefix set, share of sampled own CPU only. Independent captures; not an OFF/ON performance comparison or measured gain.')
x['recovery']=json.loads((O.parent/'t2816/recovery.json').read_text())
x['T2806_publication']=json.loads((O.parent/'t2806/final-remote.json').read_text())
x['artifact_hashes']={n:sha(O/n) for n in ['validation.json','elf-gates.json','corrected-shim.receipt.json','corrected-shim.o','control/receipt.json','control/thor.map','control/thor.elf']}
x['limits']+=x['identity']['limits']+['No performance gain attributed to this bank correction. Whole-wrapper aggregate is symbol self sampling, not inclusive cycles; sceSaveData strncmp has no unique attribution here.'];(M/'result.json').write_text(json.dumps(x,indent=2)+'\n');(O/'result.json').write_text(json.dumps(x,indent=2)+'\n')
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';assert not subprocess.check_output([adb,'-s','ff1a3e43','shell',"ps -A | grep -E 'lift-host|thor.elf|pad-input|pad-absent|simpleperf' || true"],text=True).strip()
subprocess.run(['git','add','metadata/tasks/T2816'],cwd=W,check=True);subprocess.run(['git','commit','-m','profile: publish corrected T2592 reference self CPU ranking (T2816)'],cwd=W,check=True);subprocess.run(['git','push','origin','HEAD:refs/heads/e1/t2816-recover-profile','HEAD:refs/heads/entrega/2816-recover-profile'],cwd=W,check=True)
c=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();r=subprocess.check_output(['git','ls-remote','origin','refs/heads/e1/t2816-recover-profile','refs/heads/entrega/2816-recover-profile'],cwd=W,text=True);assert len(r.splitlines())==2 and all(l.split()[0]==c for l in r.splitlines());(O/'final-remote.json').write_text(json.dumps(dict(commit=c,remote=r),indent=2));print('PUBLISHED',c,flush=True)
