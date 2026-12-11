"""Validate the explicit 465+1 inventory, then regenerate with committed sources."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2273-jump-metadata';G=Path('C:/src/PS4Recomp-e1-native-compose')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def git(*args):return subprocess.check_output(['git','-C',str(G),*args])
def main():
 assert json.loads((O/'inventory.json').read_text())['status']=='PASS_METADATA_EQUALITY'
 assert min(shutil.disk_usage(p).free for p in ['C:/','V:/'])>40*1024**3
 m=json.loads((R/'out/t2213-f3-corpus/input-manifest.json').read_text())
 expected={f'code_{n:03}.s' for n in range(465)}|{'guest_modules_synth.s'}
 assert len(m['inputs'])==466 and {x['name'] for x in m['inputs']}==expected
 for x in m['inputs']:
  p=Path(x['path'].replace('/mnt/v/','V:/'));assert sha(p)==x['sha256']
 image=Path(m['image']['path'].replace('/mnt/v/','V:/'));assert sha(image)==m['image']['sha256']
 old=json.loads((R/'out/t1967/receipt.json').read_text())
 assert len(old['rows'])==466 and {Path(x['source']).name for x in old['rows']}==expected
 inv=json.loads((R/'out/t2249-f3-abi2/t2236-inventory.json').read_text());assert inv['files']==465 and inv['missing']==['code_465.s']
 save(O/'inventory-resolution.json',dict(task='T2273',object_count=466,numbered_chunks=465,numbered_range='code_000.s..code_464.s',synthetic_source='guest_modules_synth.s',code_465='Not a member of the frozen T1967/T2213 inventory; synthetic member completes 466.',inputs_sha256=sha(R/'out/t2213-f3-corpus/input-manifest.json'),prior_receipt_sha256=sha(R/'out/t1967/receipt.json'),original_inventory_sha256=sha(R/'out/t2249-f3-abi2/t2236-inventory.json'),all_input_hashes_match=True,no_omissions=True))
 commit=git('rev-parse','HEAD').decode().strip();rows=[]
 for name in git('ls-files').decode().splitlines():
  if not(name.endswith('.go') or name in ('go.mod','go.sum','vendor/modules.txt')):continue
  p=G/name;blob=git('show',commit+':'+name);local=p.read_bytes()
  # Remove checkout-only CRLF to make compiler input bytes equal the committed blob.
  if local!=blob:
   assert local.replace(b'\r\n',b'\n')==blob,(name,'non-EOL source mismatch');p.write_bytes(blob)
  assert p.read_bytes()==blob
  rows.append(dict(path=name,sha256=sha(p),blob_sha256=hashlib.sha256(blob).hexdigest()))
 save(O/'generator-sources.json',dict(repository=str(G),commit=commit,files=rows))
 with (O/'generator-build.log').open('w') as log:subprocess.run(['go','build','-o',str(O/'relift.exe'),'./cmd/t2213'],cwd=G,stdout=log,stderr=subprocess.STDOUT,check=True)
 cmd=[str(O/'relift.exe'),str(image),str(R/'out/t2213-f3-corpus/inputs'),str(O/'emitted')]
 generation=dict(task='T2273',generator_commit=commit,generator_executable_sha256=sha(O/'relift.exe'),command=cmd,profiler=False,PF_liveness=True,CF_OF_AF_conservative=True,source_manifest_sha256=sha(O/'generator-sources.json'),utc_start=datetime.datetime.now(datetime.timezone.utc).isoformat())
 save(O/'generation.json',generation)
 with (O/'relift.log').open('w') as log:result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 generation.update(returncode=result.returncode,utc_end=datetime.datetime.now(datetime.timezone.utc).isoformat());save(O/'generation.json',generation)
 assert result.returncode==0
 emitted=list((O/'emitted').glob('code_*/*.s'));assert len(emitted)==465
 assert all(b'pf_bridge' not in p.read_bytes() for p in emitted)
 print('GENERATED',len(emitted),'plus explicit synthetic source; profiler OFF')
if __name__=='__main__':main()
