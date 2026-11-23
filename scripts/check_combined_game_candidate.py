"""Controls over the actual candidate snapshot; no candidate input is mutated."""
import argparse,copy,json,sys
from pathlib import Path
import cpu_abi,link_guard,link_verify
from check_combined_game_log import validate
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--out',type=Path);a=p.parse_args();s=a.stage.resolve();out=a.out.resolve() if a.out else s/'controls';out.mkdir(exist_ok=False)
build=(s/'build-id.txt').read_text().strip();m=json.loads((s/'link-manifest.json').read_text());snap=m['after'];policy=json.loads((s/'policy.json').read_text());records=[]
def reject(name,fn):
 try:fn()
 except (ValueError,AssertionError) as e:records.append({'case':name,'rejected':True,'reason':str(e)});return
 raise AssertionError('accepted '+name)
x=copy.deepcopy(snap);key=next(iter(x['files']));x['files'][key]['sha256']='0'*64;reject('changed-real-input',lambda:link_guard.enforce_policy(x,policy))
x=copy.deepcopy(snap);key=next(iter(x['members']));x['members'][key]='0'*64;reject('changed-real-archive-member',lambda:link_guard.enforce_policy(x,policy))
x=copy.deepcopy(snap);x['files'].pop(next(iter(x['files'])));reject('missing-real-input',lambda:link_guard.enforce_policy(x,policy))
# Explicitly allow a wrong-ABI digest: the independent CPU ABI check must still reject it.
obj=Path(snap['files'][snap['rsp'][0]]['path']);data=obj.read_bytes();assert cpu_abi.ABI_ID in data
bad=out/'wrong.o';bad.write_bytes(data.replace(cpu_abi.ABI_ID,cpu_abi.ABI_ID.replace(b'ME1CPU2',b'ME1CPU1')))
reject('wrong-abi-actual-object',lambda:cpu_abi.require([bad]));bad.unlink()
reject('untagged-actual-runtime',lambda:cpu_abi.require([s/'objects/crash_report.o']))
nro=next((s/'delivery/switch').glob('*.nro'));mutated=out/'text-mutated.nro';data=bytearray(nro.read_bytes());data[0x1000]^=1;mutated.write_bytes(data)
reject('nro-text-mutated',lambda:link_verify.compare(s/'candidate.elf',mutated,'libgcc'));mutated.unlink()
text=f'COMBINED_BOOT build={build} entry=0x80 visual=unverified\nCOMBINED_INIT_MAIN build={build}\nCOMBINED_RUNTIME_THREAD build={build}\nCOMBINED_CONTEXT build={build} same_main=1 cpu=0x1234 quota=1000\nCOMBINED_PROGRESS build={build} hle=100 switches=2 submitflip=1 visual=unverified\n'
assert validate(text,build)['status']=='CPU_PROGRESS_ONLY'
for name,t in [('missing-boot',text.split('\n',1)[1]),('wrong-id',text.replace(build,'wrong')),('wrong-context',text.replace('same_main=1','same_main=0')),('wrong-quota',text.replace('quota=1000','quota=0')),('no-fibers',text.replace('switches=2','switches=0')),('no-flips',text.replace('submitflip=1','submitflip=0')),('duplicate-run',text+text),('embedded-NUL',text+'EXTRA corrupt=\x00\n'),('truncated-tail',text+'COMBINED_PROGRESS build='),('null-cpu',text.replace('cpu=0x1234','cpu=0x0'))]:reject(name,lambda t=t:validate(t,build))
(out/'results.json').write_text(json.dumps({'status':'PASS','scope':'negative controls on copies/snapshots; positive report is synthetic, not Horizon','negative_cases':records},indent=2)+'\n');print('COMBINED_CONTROLS_PASS',len(records))
