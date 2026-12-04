"""Prelink gate for every emitted Snapshots definition and mandatory producer receipt.
Pass the final archive plus object manifests/compile receipts. Missing receipts or
old header/weak-object sizes reject the composition; this is not a full ISA audit.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,re
NM='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def definitions(path):
 p=subprocess.run([NM,'-A','-S','-C','--defined-only',str(path)],capture_output=True,text=True,check=True);rows=[]
 for line in p.stdout.splitlines():
  if not line.endswith(' T8::Profile::snapshots'):continue
  m=re.match(r'^(.*):([0-9a-f]+)\s+([0-9a-f]+)\s+([a-zA-Z])\s+T8::Profile::snapshots$',line);assert m,line
  prefix=m[1];member=prefix.rsplit(':',1)[-1]if ':'in prefix else Path(prefix).name
  rows.append(dict(member=member,bytes=int(m[3],16),binding=m[4],line=line))
 return rows
def archive_hashes(path):
 b=Path(path).read_bytes();assert b[:8]==b'!<arch>\n';i=8;names=b'';out={}
 while i<len(b):
  hd=b[i:i+60];assert hd[58:]==b'`\n';n=hd[:16].decode().strip();z=int(hd[48:58]);v=b[i+60:i+60+z];i+=60+z+(z%2)
  if n=='//':names=v;continue
  if n=='/':continue
  if n.startswith('/')and n[1:].isdigit():n=names[int(n[1:]):].split(b'/\n',1)[0].decode()
  else:n=n.rstrip('/')
  if n in out:raise ValueError('duplicate archive member '+n)
  out[n]=hashlib.sha256(v).hexdigest()
 return out
def manifest_rows(path):
 d=json.loads(Path(path).read_text());
 if d.get('producer_kind')=='compile_wrapper':
  artifact=Path(str(path).removesuffix('.receipt.json'));artifact=artifact if artifact.is_file()else Path(d['object']['path']);return [dict(member=d['object']['name'],path=str(artifact),sha256=d['object']['sha256'],receipt=str(path))]
 return d.get('objects',[])
def audit(archive,manifests,contract,reference):
 expected_defs=definitions(reference);assert len(expected_defs)==1;size=expected_defs[0]['bytes'];assert size==contract['expected_snapshot_bytes'],'reference ABI is not the fixed T3150 Switch ABI';defs=definitions(archive);members=archive_hashes(archive);required=set(contract['mandatory_members'])|{r['member']for r in defs};expected_headers={Path(p).name:h for p,h in contract['headers'].items()};errors=[];results={};candidates={}
 for path in manifests:
  for row in manifest_rows(path):candidates.setdefault(row['member'],[]).append(row)
 for name,entries in candidates.items():
  if name in members:continue
  row=entries[-1];artifact=Path(row['path'])
  if artifact.is_file()and b'snapshotsE'in artifact.read_bytes():
   direct=definitions(artifact)
   if direct:defs.extend(direct);required.add(name);members[name]=row['sha256']
 for r in defs:
  if r['bytes']!=size:errors.append(dict(member=r['member'],reason='incompatible_Snapshots_storage',actual=r['bytes'],expected=size))
 for name in sorted(required):
  entries=candidates.get(name,[]);matching=[r for r in entries if r['sha256']==members.get(name)];row=matching[-1]if matching else None
  if row is None:errors.append(dict(member=name,reason='missing_receipt_for_effective_archive_member'));continue
  artifact=Path(row['path']);recpath=Path(row['receipt']);rec=json.loads(recpath.read_text());why=[]
  if not artifact.is_file()or sha(artifact)!=row['sha256']or rec['object']['sha256']!=row['sha256']:why.append('artifact_receipt_hash_mismatch')
  if row.get('receipt_sha256')and sha(recpath)!=row['receipt_sha256']:why.append('receipt_file_hash_mismatch')
  if rec['compile_returncode']!=0:why.append('failed_compile')
  canonical=json.dumps({k:v for k,v in rec.items()if k!='receipt_digest_sha256'},sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
  if hashlib.sha256(canonical).hexdigest()!=rec.get('receipt_digest_sha256'):why.append('invalid_canonical_receipt_digest')
  if any(e.get('git_blob_sha256')!=e.get('sha256_before')or e.get('sha256_before')!=e.get('sha256_after') for e in rec['sources']+rec['headers']):why.append('source_header_blob_mismatch')
  seen={}
  for h in rec['headers']:
   short=Path(h['git_path']).name
   if short in expected_headers:
    seen[short]=h['git_blob_sha256']
    if h['git_blob_sha256']!=expected_headers[short]:why.append('incompatible_header:'+h['git_path'])
  for short in ['t8_frame_profile.h','lift_vc_profile.h']:
   if short not in seen:why.append('missing_header_provenance:'+short)
  for item in definitions(artifact):
   if item['bytes']!=size:why.append('object_Snapshots_storage_mismatch')
  results[name]=dict(path=str(artifact),sha256=row['sha256'],headers=seen,compatible=not why,reasons=why)
  errors.extend(dict(member=name,reason=e)for e in why)
 return dict(task='T3177',status='PASS_SNAPSHOTS_COMPATIBILITY'if not errors else 'REBUILD_OR_RECEIPTS_REQUIRED',archive=str(archive),archive_sha256=sha(archive),expected_snapshot_bytes=size,reference=str(reference),reference_sha256=sha(reference),definitions=defs,required_members=sorted(required),objects=results,errors=errors,limits='Checks effective archive member bytes and compiled header receipts; final linker selection/ISA and physical behavior are separate gates.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);p.add_argument('--manifest',type=Path,action='append',default=[]);p.add_argument('--reference',type=Path,default=Path('/mnt/v/masseffect/me1-sw2/out/t3161-joint-build/backend.cpp.o'));p.add_argument('--output',type=Path,required=True);a=p.parse_args();contract=json.loads((Path(__file__).parent/'headers.json').read_text());r=audit(a.archive,a.manifest,contract,a.reference);a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_text(json.dumps(r,indent=2));print(r['status'],'errors',len(r['errors']),'required',','.join(r['required_members']));raise SystemExit(0 if not r['errors']else 2)
