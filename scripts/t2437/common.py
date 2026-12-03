"""Configuration and hash-certified input selection; no implicit new scans."""
from pathlib import Path
import argparse,json,hashlib
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def configuration():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,required=True);a=p.parse_args();return load(a.config)
def certificates(root):
 r=Path(root);p=r/'out/t2422-f4-object-isa/verification.json';d=load(p)
 assert sha(p)=='3dcbbe2633a1f24e55b2f73440f92ab0c6e62d072e286f7fd2ab665aa32e6d88','T2422 receipt identity changed'
 out={x['sha256']:x for x in d['audited_objects']}
 q=r/'out/t2423-audio-order/isa.json';audio=load(q);assert sha(q)=='47227be8612e3877ef1c16fa42999426b4f9fb65bca6c171d1f1ac2caeebfbc1','T2423 receipt identity changed'
 assert audio['status']=='PASS_NEW_OBJECT_ONLY_FINAL_BINDING_PENDING'
 out[audio['sha256']]=audio
 for row in out.values():
  assert sha(row['audit_result'])==row['audit_result_sha256']
  a=load(row['audit_result']);assert not a['prohibited'] and not a['observed_sme_sve'] and not row['raw_forbidden_hits']
 return out,{str(p):sha(p),str(q):sha(q)}
def classify(path,digest,baseline,certs):
 if digest in baseline:return 'BASELINE_IDENTICAL'
 assert digest in certs,'Uncertified changed input: '+path
 return 'CERTIFIED_OBJECT'
def dispatch_gate(c,certs):
 import subprocess,sys
 r=Path(c['root']);proof=load(r/'out/t2431-dispatch/recipe.json')
 assert sha(r/'out/t2431-dispatch/recipe.json')=='b97e1fe33c35884331b721da83a0af52595a7c6b5e42e333f2393b93c896dbcc'
 assert proof['classification']=={'549':'R_AARCH64_TLSLE_ADD_TPREL_HI12','551':'R_AARCH64_TLSLE_ADD_TPREL_LO12_NC'}
 holes=[x for x in certs.values() if x.get('unclassified_relocation_types')]
 assert len(holes)==1 and holes[0]['sha256']==proof['dispatch_sha256'] and holes[0]['unclassified_relocation_types']==[549,551]
 check=load(r/'out/t2431-dispatch/check.json');assert check['status']=='PASS_ISOLATED_LINKER_COMPATIBILITY' and check['elf_sha256']==sha(r/'out/t2431-dispatch/harness.elf')
 assert check['resolved_tprel']==check['expected_tprel']
 output=Path(c['output'])/'dispatch-tls.json'
 subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'t2440/tls.py'),'--elf',c['elf'],'--map',c['map'],'--output',str(output)],check=True)
 d=load(output);assert d['status']=='PASS_DISPATCH_TLS_FINAL_RESOLUTION_ONLY'
 assert d['dispatch_sha256']==proof['dispatch_sha256'] and d['elf_sha256']==sha(c['elf']) and d['map_sha256']==sha(c['map'])
 return d
