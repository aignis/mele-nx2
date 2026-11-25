#!/usr/bin/env python3
"""Exercise the control on an exact available Switch link and closed negatives."""
from pathlib import Path
import argparse,json,subprocess,sys,hashlib
r=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--closure',type=Path,required=True);p.add_argument('--catalog',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
script=r/'scripts/t49_switch_link_control.py';policy=r/'tests/t49_link_control/policy.json';commands=[]
def run(cmd,label,rc=0,reason=None):
 q=subprocess.run([str(x) for x in cmd],cwd=r,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(a.out/(label+'.log')).write_text(q.stdout)
 commands.append({'label':label,'command':[str(x) for x in cmd],'expected_rc':rc,'actual_rc':q.returncode,'expected_reason':reason})
 (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert q.returncode==rc,(label,q.stdout)
 if reason:assert reason in q.stdout,(label,q.stdout)
 print('PASS',label,flush=True)
run([sys.executable,'-B',r/'tests/t49_link_control/test_ownership.py'],'map-ownership-unit-tests')
base=[sys.executable,'-B',script,'--closure',a.closure,'--catalog',a.catalog]
run([*base,'--policy',policy,'--out',a.out/'positive.json'],'available-switch-link')
bad=json.loads(policy.read_text());next(g for g in bad['groups'] if g['name']=='fast_libc')['provider']=['sw_libc_shims.o'];wrong=a.out/'wrong-provider.json';wrong.write_text(json.dumps(bad,indent=2)+'\n')
run([*base,'--policy',wrong,'--out',a.out/'negative-provider.json'],'negative-selected-provider',1,'PROVIDER_MISMATCH lift_fast_memcpy')
run([*base,'--policy',policy,'--require-native','--out',a.out/'negative-native.json'],'negative-old-link-is-not-native-ready',1,'NATIVE_RESERVATION_SYMBOLS_MISSING')
positive=json.loads((a.out/'positive.json').read_text());assert positive['profile']=='available-link-inventory-only';assert positive['native_composition'].startswith('BLOCKED');assert len(positive['missing_native_symbols'])==4
summary={'status':'PASS','scope':'Control tested against the sealed exact Switch 10b link, not a final T40 two-core ELF; host CPU-only evidence cannot replace the missing production link.','identity':positive['identity'],'selected_groups':[{**{k:g[k] for k in ['group','missing']},'providers':[{'name':s['name'],**s['provider']} for s in g['selected']]} for g in positive['groups']],'reservation_links':positive['reservation_links'],'tests':commands,'native_composition':positive['native_composition'],'blocked_dependencies':positive['blocked_dependencies'],'control_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),'abi_tool_sha256':hashlib.sha256((r/'scripts/e2_abi_inventory.py').read_bytes()).hexdigest(),'full_evidence':str(a.out)}
(a.out/'result.json').write_text(json.dumps(summary,indent=2)+'\n');print('T49_TESTS_PASS; NATIVE_COMPOSITION_REMAINS_BLOCKED',flush=True)
