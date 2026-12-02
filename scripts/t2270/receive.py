"""Validate final bindings delivery only; never compile, link, launch or FTP."""
import argparse,json,hashlib,re
from pathlib import Path
W=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def validate(m,r):
 assert m['schema']==1 and m['final'] is True and m['scope']=='5219-bindings'
 assert m['base_commit']==r['base_commit']
 assert re.fullmatch('[0-9a-f]{40}',m['source_commit']) and m['source_commit']==m['remote_commit']
 assert m['changed_source_paths'] and all(p.startswith('renderer/') for p in m['changed_source_paths'])
 assert m['source_delta_only_bindings'] is True and m['runtime_trace'] is False and m['renderer_trace'] is False
 assert m['consumer_closure'] and len(m['consumer_closure'])==len(set(m['consumer_closure']))
 rows=m['objects'];assert len(rows)==len(m['consumer_closure']) and {x['member'] for x in rows}==set(m['consumer_closure'])
 assert len({str(Path(x['path']).resolve()) for x in rows})==len(rows)
 for x in rows:
  assert Path(x['path']).is_absolute() and Path(x['receipt']).is_absolute()
  assert not any(s in Path(x['path']).parts for s in ['t2248-diagnostic','t2234-trace-switch','t2230-trace','t2262-runtime-off','t2249-f3-abi2','t2256-f3-complete'])
  assert sha(x['path'])==x['sha256'] and sha(x['receipt'])==x['receipt_sha256']
  rec=json.loads(Path(x['receipt']).read_text());assert rec['compile_returncode']==0 and rec['object']['sha256']==x['sha256']
  assert '-DT2217_TRACE=0' in rec['command'] and '-DT2217_TRACE=1' not in rec['command']
  assert rec['sources'] and all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in rec['sources']+rec['headers'])
 assert sha(m['equivalence_receipt'])==m['equivalence_receipt_sha256']
 return dict(status='DELIVERY_IDENTITIES_VALIDATED_NOT_LINKED',source_commit=m['source_commit'],objects=rows,pending=['Bindings-only source delta verification and coherent full closure/archive membership against F2','Clean NRO link/QEMU/check_nro and final review/ISA parallel','Physical correction/performance evidence; no optimization acceptance implied'])
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rp=W/'metadata/tasks/T2270/recipe.json';r=json.loads(rp.read_text());m=json.loads(a.manifest.read_text());v=validate(m,r);v.update(recipe_sha256=sha(rp),manifest_sha256=sha(a.manifest));assert not a.out.exists(),'Refuse overwrite';a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(v,indent=2)+'\n');print(v['status'])
if __name__=='__main__':main()
