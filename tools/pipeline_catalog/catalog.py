#!/usr/bin/env python3
"""Local-only observed pipeline bundles; do not commit game blobs/catalogs."""
import argparse,hashlib,json,struct,subprocess,shutil,re
from pathlib import Path

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 b=p.read_bytes()
 if len(b)<80 or b[64]!=0 or any(b[65:72]):raise ValueError('bad envelope '+str(p))
 n=struct.unpack_from('<Q',b,72)[0]
 if not 0<n<=64*1024*1024 or n!=len(b)-80:raise ValueError('bad length '+str(p))
 return b[:64].decode('ascii'),b[80:]
def build(a):
 a.out.mkdir(parents=True,exist_ok=False);blobs=a.out/'blobs';blobs.mkdir()
 # Check envelopes before passing trusted, local ABI data to the native reader.
 for path in a.cache.iterdir():
  if path.suffix in ['.key','.meta','.spv','.bin']:read(path)
 inspected=json.loads(subprocess.check_output([str(a.inspector),str(a.cache)],text=True))
 meta={x['file']:x for x in inspected['meta']};files={};identities=set()
 for p in sorted(a.cache.iterdir()):
  if p.suffix not in ['.key','.meta','.spv','.bin']:continue
  ident,payload=read(p);identities.add(ident);h=sha(p);shutil.copyfile(p,blobs/h)
  files[p.name]={'sha256':h,'bytes':p.stat().st_size,'payload_sha256':hashlib.sha256(payload).hexdigest()}
 if len(identities)!=1:raise ValueError('mixed cache identities')
 inv=json.loads(a.inventory.read_text());aliases={}
 for pgm in inv['programs']:
  for alias in pgm.get('bytecode_aliases',[]):aliases.setdefault(int(alias,16),[]).append({'sha256':pgm['sha256'],'stage':pgm['stage'],'index':pgm['i']})
 recipes=[]
 for key in inspected['keys']:
  stages=[];missing=[]
  for slot,h in enumerate(key['stage_hashes']):
   if not h:continue
   name=f'{h:#018x}.meta';m=meta.get(name)
   if not m:missing.append(name);continue
   spv=f"{m['program_hash']:#018x}_{m['permutation_index']}.spv"
   if spv not in files:missing.append(spv)
   stages.append(dict(slot=slot,variant_hash=f'{h:016x}',metadata=name,spirv=spv,**{k:v for k,v in m.items() if k!='file'},asset_candidates=aliases.get(m['program_hash'],[])))
  recipes.append(dict(id=key['file'][:-4],classification='observed',provenance={'cache':str(a.cache),'replay_log':str(a.log),'replay_log_sha256':sha(a.log)},state=key,stages=stages,missing=missing,complete=not missing))
 counts={k:sum(r['state']['kind']==k for r in recipes) for k in ['graphics','compute']}
 catalog={'source_profile_directory':a.cache.parent.name,'source_generation':a.cache.name,'schema':'me1-observed-recipes-1','identity':next(iter(identities)),'profile':files['profile.bin'],'inventory':{'path':str(a.inventory),'sha256':sha(a.inventory)},'files':files,'recipes':recipes,'asset_reconstructed_recipes':0,'unknowns':['asset-only pipeline pairings and fixed function state','cross-ABI validity','console profile compatibility','exact menu key intersection'],'counts':counts}
 (a.out/'catalog.json').write_text(json.dumps(catalog,indent=2)+'\n')
 print(json.dumps({'recipes':counts,'complete':sum(r['complete'] for r in recipes),'metadata':len(meta),'spirv':sum(n.endswith('.spv') for n in files),'asset_reconstructed_recipes':0}))
def materialize(a):
 c=json.loads((a.catalog/'catalog.json').read_text());a.out.mkdir(parents=True,exist_ok=False)
 for name,f in c['files'].items():
  if Path(name).name!=name:raise ValueError('unsafe name')
  p=a.catalog/'blobs'/f['sha256']
  if sha(p)!=f['sha256'] or p.stat().st_size!=f['bytes']:raise ValueError('hash/size mismatch '+name)
  identity,payload=read(p)
  if identity!=c['identity'] or hashlib.sha256(payload).hexdigest()!=f['payload_sha256']:raise ValueError('identity/payload mismatch')
  shutil.copyfile(p,a.out/name)
 print('MATERIALIZED',len(c['files']))
if __name__ == "__main__":
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True)
 b=s.add_parser('build')
 for n in ['cache','inventory','inspector','log','out']:b.add_argument('--'+n,type=Path,required=True)
 b=s.add_parser('materialize')
 for n in ['catalog','out']:b.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();(build if a.cmd=='build' else materialize)(a)
