"""Exclusive, serial default/alternate-root QEMU controls, with no dump copy."""
import argparse,hashlib,json,os,re,subprocess,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--delivery',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=a.resume)
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
b=json.loads((a.delivery/'build.json').read_text())
default=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1')
alternate=a.output/'alternate game'
if not alternate.is_symlink():alternate.symlink_to(default,target_is_directory=True)
assert alternate.resolve()==default.resolve()
results=[];sets=[]
for label,root in [('default',None),('alternate',str(alternate))]:
 manifest=a.output/(label+'.json');current=dict(b,t933_root=root);save(manifest,current)
 cmd=[sys.executable,str(ROOT/'tests/t933/run.py'),'--build',str(manifest),'--out',str(a.output/label),'--runs','1']
 if not (a.resume and (a.output/label/'1/result.json').exists()):
  with (a.output/(label+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
 actual=json.loads((a.output/label/'identity.json').read_text());assert actual['binary_sha256']==b['binary_sha256']
 assert 'ME1_FAST_HLE=1' in actual['command']
 assert ('ME1_GAME_ROOT='+root in actual['command']) if root else not any(x.startswith('ME1_GAME_ROOT=') for x in actual['command'])
 case=a.output/label/'1';result=json.loads((case/'result.json').read_text());assert result['stop']=='SEALED150',result
 assert result['status']=='MEASURED_PENDING_EQUIVALENCE',result
 rows=(case/'resource-opens.tsv').read_text().splitlines();normalized=set();harness=[];expected_root=str(root or default)+'/'
 for line in rows:
  fields=line.split('\t',4);assert len(fields)==5, line
  status,dev,ino,size,path=fields
  if not path.startswith(expected_root):
   assert re.fullmatch(r'snapshots/cap-[0-9]{6}\.bin',path),(label,path)
   harness.append(fields);continue
  rel=path[len(expected_root):]
  normalized.add((status,dev,ino,size,rel))
  if status=='0':assert (alternate/rel).resolve()==(default/rel).resolve()
 assert normalized
 sets.append(normalized);results.append(dict(label=label,root=str(root or default),opens=len(rows),harness_opens=len(harness),unique=len(normalized),successful=sum(x[0]=='0' for x in normalized),result=result))
 save(a.output/(label+'-resources.json'),sorted(normalized))
report=dict(status='PASS' if sets[0]==sets[1] else 'RESOURCE_SET_MISMATCH',runs=results,same_resource_identity=sets[0]==sets[1],only_default=sorted(sets[0]-sets[1]),only_alternate=sorted(sets[1]-sets[0]),alternative_is_symlink=True,duplicated_dump=False,FAST_HLE=1,base='885e9288',performance_claim=False,c_free_after=shutil.disk_usage('/mnt/c').free)
save(a.output/'validation.json',report)
assert report['same_resource_identity'],report
print('PASS default/alternate 30->150, identical open resources/dev/inode/size, no dump copy')
