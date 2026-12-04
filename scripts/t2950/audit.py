from pathlib import Path
import json,hashlib,subprocess,re,argparse
p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();out=a.out;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((out/'receipt.json').read_text());execution={}
for mode,symbol,absent in [('instruction','tree_step','candidate_budget'),('block','candidate_budget','tree_step')]:
 binary=out/(mode+'.elf');assert sha(binary)==r['binaries'][mode]
 dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(binary)],text=True);nm=subprocess.check_output(['nm',str(binary)],text=True)
 assert re.search(r'\bbl\s+[0-9a-f]+\s+<[^>]*'+symbol+'[^>]*>',dis)
 assert absent not in nm
 (out/(mode+'.disassembly')).write_text(dis);(out/(mode+'.nm')).write_text(nm)
 log=(out/(mode+'.log')).read_text();execution[mode]=dict(step_calls=len([l for l in log.splitlines() if l.startswith('STEP ')]),writes=len([l for l in log.splitlines() if l.startswith('WRITE ')]),binary_sha256=sha(binary),disassembly_sha256=sha(out/(mode+'.disassembly')))
 assert 'registrations=2 callbacks=0 order=2f00040,1cf4860' in log
assert execution['block']['step_calls']<execution['instruction']['step_calls']
for n,h in r['compiled'].items():assert sha(out/'source'/n)==h
root=Path('/mnt/v/masseffect/me1-sw2');m=json.loads((root/'out/t2931/manifest.json').read_text());preserved={}
for mode in ['instruction','block']:
 name=m[mode]['binary'].replace('V:\\','/mnt/v/').replace('\\','/');b=Path(name);assert sha(b)==m[mode]['binary_sha256'];preserved[m['labels'][mode]]=dict(path=str(b),sha256=sha(b))
r.update(effective_execution=execution,preserved_timing_binaries=preserved)
(out/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(execution))
