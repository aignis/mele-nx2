"""Three independent native83 producer processes, package comparison and compatibility checks."""
from pathlib import Path
import argparse,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2]
def hashes(p):return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.iterdir()) if f.is_file()}
def main():
 p=argparse.ArgumentParser()
 for arg in ['producer','source','manifest','out','tree','reference']:p.add_argument('--'+arg,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);packages=[]
 for i in range(3):
  run=a.out/str(i)
  subprocess.run(['python3',str(R/'tests/t985/run_compute.py'),'--producer',str(a.producer),'--source',str(a.source),'--manifest',str(a.manifest),'--out',str(run)],check=True)
  packages.append(run/'package')
 baseline=hashes(packages[0]);baseline.pop('provenance.json')
 for pkg in packages[1:]:
  check=hashes(pkg);check.pop('provenance.json');assert check==baseline,'independent process output mismatch'
 old=hashes(a.reference)
 for name,digest in baseline.items():
  if name.endswith(('.key','.spv')) or name=='profile.bin':assert old[name]==digest,'key/SPIRV/profile changed'
 provenance=json.loads((packages[0]/'provenance.json').read_text());provenance['reproducibility']='PASS three independent producer processes; roundtrip478 and negative sharp_idx checked in each'
 for pkg in packages:(pkg/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
 assert hashes(packages[0])==hashes(packages[1])==hashes(packages[2])
 subprocess.run(['python3',str(R/'tests/t985/validate_package.py'),'--tree',str(a.tree),'--profile',str(a.source/'profile.bin'),'--package',str(packages[0]),'--out',str(a.out/'consumer')],check=True)
 (a.out/'result.json').write_text(json.dumps(dict(status='PASS',processes=3,files=hashes(packages[0]),roundtrip478='PASS',negative_sharp_idx='PASS',unchanged='key, SPIRV, profile identity',scope='one compute permutation; graphics generation and GPU fallback pending'),indent=2)+'\n')
 print('PASS three identical packages, native83 reader, roundtrip478, sharp_idx negative')
if __name__=='__main__':main()
