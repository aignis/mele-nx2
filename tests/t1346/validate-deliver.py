from pathlib import Path
import json,hashlib,subprocess,re,shutil,concurrent.futures
R=Path('/home/icasula/e2-t1346-compose116');P=Path('/mnt/v/masseffect/me1-sw2/out/t1346-compose116');C=Path('/mnt/v/masseffect/me1-sw2/out/t1334-candidate116');O=Path('/mnt/v/masseffect/me1-sw2/out/t1346-compose116');B=Path('/mnt/v/masseffect/me1-sw2/out/t1286-compose111-corrected');W=Path('/home/icasula/e2-t1286-compose111-corrected');N='116-command-blackbox-ME1';D=R/'runtime/switch'/('build-'+N);E=D/(N+'-nx2.elf');A=R/'dist'/(N+'.nro')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for data in iter(lambda:f.read(4*1024*1024),b''):h.update(data)
 return h.hexdigest()
def gate(cmd,name):
 with (O/name).open('w') as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=f,check=True)
def main():
 O.mkdir(exist_ok=True);identity=json.loads((P/'identity-prepared.json').read_text());recipe=json.loads((C/'compose-recipe.json').read_text())
 assert sha(C/'libshadps4_videocore_sw2.a')==identity['archive_sha256']==recipe['archive_sha256']
 assert sha(C/'compose-recipe.json')==identity['recipe_sha256']
 assert {p.name:sha(p) for p in D.glob('*.o')}==identity['runtime']
 for p,h in identity['archives'].items():assert sha(p)==h,p
 for p,h in identity['corpus'].items():assert sha(p)==h,p
 arcs=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
 expected=set(identity['archives']);old=str(W/'out/t1286-compose111-corrected/e3-inputs/libshadps4_videocore_sw2.a');assert old in expected
 actual=arcs(D/(N+'.map'));assert actual==(expected-{old})|{str(C/'libshadps4_videocore_sw2.a')},(actual^expected)
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  jobs=[pool.submit(gate,['python3',B/'effective-build/scripts/check_nro.py',A,E],'check_nro.log'),pool.submit(gate,['python3',W/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(gate,['python3',B/'scripts/t1286_binary.py',E,A,O/'binary'],'binary.log')]
  for j in jobs:j.result()
 assert 'RESULT: PASS' in (O/'check_nro.log').read_text();assert not json.loads((O/'isa.json').read_text())['prohibited']
 binary=json.loads((O/'binary/receipt.json').read_text());assert binary['elf_sha256']==sha(E) and binary['nro_sha256']==sha(A)
 for p in [E,A,D/(N+'.map')]:shutil.copy2(p,O/p.name)
 for p in P.iterdir():
  if p.is_file() and p.parent!=O:shutil.copy2(p,O/p.name)
 shutil.copytree(C,O/'candidate-inputs',dirs_exist_ok=True)
 (O/'identity-effective.json').write_text(json.dumps(identity|dict(task='T1346 (composición y entrega 116)',status='FULL NRO; SINGLE REVIEW PENDING; NO FTP',blocker='Investigador APTO required before FTP',composition_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1346-compose116',NRO=dict(name=A.name,bytes=A.stat().st_size,sha256=sha(A)),ELF=dict(name=E.name,sha256=sha(E)),map_sha256=sha(D/(N+'.map')),build_id=re.search(r'artifact ID=([0-9a-f]+)',(O/'check_nro.log').read_text()).group(1),effective_archives={p:sha(p) for p in sorted(actual)},QEMU='REUSED exact object bank receipt and hashes in reused-checks.json; no full NRO emulation',check_nro='PASS',ISA='PASS',binary_binding='PASS',physical=False,FTP=False),indent=2)+'\n')
 files={str(p.relative_to(O)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in O.rglob('*') if p.is_file() and p not in [O/'receipt.json',O/'SHA256SUMS']}
 (O/'receipt.json').write_text(json.dumps(dict(task='T1346 (composición y entrega 116)',status='REVIEW PENDING',files=files),indent=2)+'\n');(O/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in sorted(files.items())))
 print(json.dumps(json.loads((O/'identity-effective.json').read_text())['NRO']),flush=True)
if __name__=='__main__':main()
