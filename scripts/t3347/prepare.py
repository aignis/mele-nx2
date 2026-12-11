"""Stage the accepted selection; does not link before essential deltas arrive."""
import hashlib,json,shlex,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3347';B=Path('/mnt/v/masseffect/build/t3347')
G=['git','--git-dir='+str(R/'.git')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
O.mkdir(parents=True,exist_ok=True)
base=subprocess.check_output(G+['rev-parse','691a1ffd'],text=True).strip()
c=subprocess.check_output(G+['rev-parse','e2/t3347-composition'],text=True).strip()
assert subprocess.run(G+['merge-base','--is-ancestor',base,c]).returncode==0
s=load(R/'out/t3336/link-selection.json')
for p,h in s['selected']['switch'].items():assert sha(p)==h,p
assert sha(s['archive']['archive'])==s['archive']['archive_sha256']
evidence=[]
for name in ['out/t3342/delivery.json','out/t3342/producer.json','out/t3342/joint-spec.json','out/t3342/joint-result.json','out/t3342/spec-patch.json','out/t3330/lifecycle/results.json','out/t3330/lifecycle/artifacts.json','out/t3330/lifecycle/pins.json']:
 p=R/name;evidence.append(dict(path=str(p),sha256=sha(p)))
cmd=s['commands']['switch'][:]
cmd[cmd.index('-o')+1]=str(B/'switch.elf')
cmd=[('-Wl,-Map,'+str(B/'switch.map') if a.startswith('-Wl,-Map,') else a)for a in cmd]
s.update(source_commit=c,accepted_base=base,stage='BASELINE_ONLY_NOT_LINKABLE',commands=dict(s['commands'],switch=cmd),pending=['T3344 closure delta and final headers','T3345 scene delta and final headers','E3 provider diagnosis','Final dependency gate and affected consumer rebuilds'])
(O/'baseline-selection.json').write_text(json.dumps(s,indent=2))
(O/'preparation.json').write_text(json.dumps(dict(task='T3347',commit=c,accepted_base=base,status='WAITING_ESSENTIAL_DELTAS',baseline_selection_sha256=sha(O/'baseline-selection.json'),retained_evidence=evidence,lifecycle_rerun=False,previous_ISA_not_applicable=True,previous_review_not_applicable=True,complete=False,global_pass=False),indent=2))
print('PASS baseline selection hashes; retained evidence',len(evidence),'; no link performed')
