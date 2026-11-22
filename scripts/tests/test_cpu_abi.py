"""A real guarded link rejects untagged/wrong-ABI objects even with allowed hashes."""
import json,subprocess,sys,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'scripts'));import link_guard,cpu_abi
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
cc='aarch64-linux-gnu-gcc';ld='aarch64-linux-gnu-ld'
def run(args,expected=0):
 p=subprocess.run(list(map(str,args)),cwd=out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert p.returncode==expected,(args,p.stdout);return p.stdout.decode()
tag='.pushsection .me1.cpuabi,"",%progbits\n.asciz "'+cpu_abi.ABI_ID.decode()+'"\n.popsection\n'
for name,text in [('code_000','.text\n.global _start\n_start:ret\n'+tag),('guest_context','.text\n'+tag),('untagged','.text\n.global _start\n_start:ret\n'),('wrong','.text\n.global _start\n_start:ret\n'+tag.replace('ME1CPU2','ME1CPU1'))]:
 (out/(name+'.s')).write_text(text);run([cc,'-c',name+'.s','-o',name+'.o'])
(out/'corpus.rsp').write_text('code_000.o\n');command=[ld,'-Map=final.map','-o','probe.elf','code_000.o','guest_context.o'];run(command);shutil.copyfile(out/'final.map',out/'plan.map')
snap=link_guard.snapshot(out/'plan.map',out/'corpus.rsp',out);policy={'files':{k:v['sha256'] for k,v in snap['files'].items()},'members':{},'cpu_abi':cpu_abi.ABI_ID.decode()};(out/'policy.json').write_text(json.dumps(policy))
args=[sys.executable,root/'scripts/link_guard.py','--plan-map','plan.map','--map','final.map','--rsp','corpus.rsp','--policy','policy.json','--manifest','positive.json','--elf','probe.elf','--']+command
(out/'positive.txt').write_text(run(args));saved=(out/'code_000.o').read_bytes();records=[]
base_args=args.copy()
for name in ['untagged','wrong']:
 args=base_args.copy()
 (out/'code_000.o').write_bytes((out/(name+'.o')).read_bytes());bad=json.loads(json.dumps(policy));bad['changed_files']={'code_000.o':link_guard.verify.digest(out/'code_000.o')};(out/('policy-'+name+'.json')).write_text(json.dumps(bad));args[args.index('policy.json')]='policy-'+name+'.json';args[args.index('positive.json')]='rejected-'+name+'.json';text=run(args,1);assert 'incompatible CPU ABI' in text;textpath=out/(name+'.txt');textpath.write_text(text);assert not (out/('rejected-'+name+'.json')).exists();records.append({'case':name,'hash_explicitly_allowed':True,'rejected_by_ABI':True})
(out/'code_000.o').write_bytes(saved);(out/'results.json').write_text(json.dumps({'positive':'real guarded link passed','negatives':records},indent=2)+'\n');print('CPU_ABI_LINK_GUARD_PASS positive=1 incompatible_negatives=2')
