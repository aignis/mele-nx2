"""Decode actual native478 references and report closure without merging caches."""
from pathlib import Path
import argparse,json,os,struct,subprocess,hashlib
from preflight import BUILD,IDENTITY

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--decode',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=False);userdata=a.out/'userdata';userdata.mkdir()
 component='phase0-v1-'+BUILD.encode().hex();h=14695981039346656037
 for c in component.encode():h=((h^c)*1099511628211)&((1<<64)-1)
 metas={};keys=[];sources=[];ignored=[]
 for folder in ['closed-compute','closed-gfx']:
  for f in sorted((a.source/folder).iterdir()):
   if f.suffix not in ['.meta','.key']:continue
   b=f.read_bytes()
   if not b:ignored.append(str(f));continue
   assert len(b)>88 and b[:65]==IDENTITY.encode()+bytes([0])
   assert struct.unpack_from('<QQ',b,72)==(len(b)-88,h)
   assert struct.unpack_from('<I',b,88)[0]==478
   payload=a.out/(f.name+'.payload');payload.write_bytes(b[88:])
   ret=subprocess.run([str(a.decode),'meta' if f.suffix=='.meta' else 'key',str(payload)],check=True,capture_output=True,text=True,env=dict(os.environ,XDG_DATA_HOME=str(userdata)))
   decoded=json.loads(ret.stdout);sources.append(dict(file=str(f),sha256=hashlib.sha256(b).hexdigest(),decoded=decoded))
   if f.suffix=='.meta':
    assert f.name==f"0x{decoded['permutation_hash']:016x}.meta"
    metas[decoded['permutation_hash']]=decoded
   else:keys.append(dict(file=f.name,**decoded))
 missing=sorted({f'0x{ref:016x}.meta' for key in keys for ref in key['references'] if ref and ref not in metas})
 for key in keys:key['metadata_closed']=all(not ref or ref in metas for ref in key['references'])
 # Reject malformed payloads with the same serializer, rather than trusting names/header versions.
 negatives=[]
 for label,data in [('old-version',struct.pack('<IIQ',3,1,0)),('truncated',struct.pack('<II',478,1))]:
  f=a.out/label;f.write_bytes(data);ret=subprocess.run([str(a.decode),'key',str(f)],capture_output=True,text=True,env=dict(os.environ,XDG_DATA_HOME=str(userdata)))
  assert ret.returncode!=0;negatives.append(dict(case=label,returncode=ret.returncode))
 result=dict(status='PARTIAL metadata closure; no package or GPU fallback validation',sources=sources,keys=keys,missing_metadata=missing,ignored_empty=ignored,negative=negatives,
 missing_graphics_remote=[('/me1/t8-cache/CUSA19500/'+component+'/'+IDENTITY+'/profile-3023a3530f68fc66fc1f1a6e940b6a21/generation-0/'+name) for name in missing],
 required_regeneration='SPIR-V, metadata and keys must be generated together from verified guest shader code/runtime inputs; downloaded native cache files are inputs for contract checks only',
 coverage=dict(compute_metadata=len(metas),pipeline_keys=len(keys),generated_variants=0))
 (a.out/'result.json').write_text(json.dumps(result,indent=2)+chr(10));print(json.dumps(dict(keys=keys,missing_metadata=missing),indent=2))
if __name__=='__main__':main()
