"""Package only reference-closed PC stages with captured native89 pipeline keys."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,shutil
R=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False)
G=O/'generation';G.mkdir();(O/'userdata').mkdir();ENV=dict(os.environ,XDG_DATA_HOME=str(O/'userdata'))
N=Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid');V=Path('/home/icasula/e3-t1110/out/verified');PC=R/'out/t1090-final';D=R/'out/t1078/decoder-final/decode'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(args,log):
 p=subprocess.run(list(map(str,args)),env=ENV,text=True,capture_output=True);(O/log).write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(str(O/log))
 return p.stdout
proof=json.loads((V/'result.json').read_text());native=json.loads((R/'out/t1102/manifest.json').read_text());baseline=json.loads((R/'out/t1084/delivery.json').read_text());old=json.loads((PC/'result.json').read_text())
assert sha(PC/'compiler-binding.json')==proof['binding_sha256']
binding=json.loads((PC/'compiler-binding.json').read_text());assert binding['build']==baseline['build'] and binding['cache_identity']==baseline['identity'] and binding['serializer_version']==478
assert (N/'profile.bin').read_bytes()==(R/'out/t1084/package/profile.bin').read_bytes()
assert sha(D)==native['decoder_sha256']
assert all(sha(N/k)==v for k,v in native['native_files'].items())
# Bind verifier source to accepted e991053b, not merely a similarly named binary.
for f in ['compare.cpp','run.py','build.py','seed.inc']:
 assert (R/'tests/t1110'/f).read_bytes()==subprocess.check_output(['git','show','e991053b:tests/t1110/'+f],cwd=R)
by_meta={};by_spv={}
for row in proof['translations']:
 original=next(t for t in old['translations'] if t['capture']==row['capture']);folder=PC/row['capture']/'generation'
 assert original['files']=={f.name:sha(f) for f in folder.iterdir()}
 assert original['returncode']==original['audit_returncode']==original['spirv_val_returncode']==0
 assert sha(folder/row['meta'])==row['metadata']['None']
 for name,table in [(row['meta'],by_meta),(row['spv'],by_spv)]:
  if name in table:assert (folder/name).read_bytes()==table[name].read_bytes()
  table[name]=folder/name
selected={k:v for k,v in proof['keys'].items() if all(x is None or x['pc'] for x in v)}
excluded={k:v for k,v in proof['keys'].items() if k not in selected}
assert len(selected)==60 and sum(k.startswith('c_') for k in selected)==17 and sum(k.startswith('g_') for k in selected)==43
assert len(excluded)==27 and all(k.startswith('g_') for k in excluded)
origins={}
def add(src,origin,capture=None):
 target=G/src.name
 if target.exists():assert target.read_bytes()==src.read_bytes();return
 shutil.copyfile(src,target);origins[src.name]=dict(origin=origin,source=str(src),sha256=sha(src),bytes=src.stat().st_size,capture=capture or (src.parent.parent.name if origin.startswith('PC ') else None))
add(N/'profile.bin','captured native89 profile')
for key,stages in selected.items():
 add(N/key,'captured native89 pipeline state')
 for stage in stages:
  if stage is None:continue
  assert stage['pc'];add(by_meta[stage['meta']],'PC bb324005 metadata');add(by_spv[stage['spv']],'PC bb324005 SPIR-V')
# Every selected key and metadata traverses the strict full-vector decoder.
metas={};keys={};raw=O/'raw';raw.mkdir()
for f in sorted(G.iterdir()):
 data=f.read_bytes();assert data[:88]==(N/f.name).read_bytes()[:88]
 assert data[:65].rstrip(b'\0').decode()==baseline['identity']
 if f.suffix not in ['.meta','.key']:continue
 p=raw/f.name;p.write_bytes(data[88:]);kind='meta' if f.suffix=='.meta' else 'key'
 state=json.loads(run([D,kind,p],f.name+'.roundtrip.log').splitlines()[0])
 if kind=='meta':
  assert f.name==f"0x{state['permutation_hash']:016x}.meta"
  module=f"0x{state['program_hash']:016x}_{state['permutation_index']}.spv";assert module in origins
  metas[state['permutation_hash']]=dict(file=f.name,spv=module,state=state)
  n=raw/(f.name+'.native');n.write_bytes((N/f.name).read_bytes()[88:]);run([V/'compare','meta',n,p],f.name+'.functional.log')
 else:
  assert state==native['keys'][f.name];keys[f.name]=state
  n=raw/(f.name+'.native');n.write_bytes((N/f.name).read_bytes()[88:]);run([V/'compare','key',n,p],f.name+'.functional.log')
for key,info in keys.items():
 paths=[]
 for ref in info['references']:
  if not ref:paths+=['-','-'];continue
  assert ref in metas;name=metas[ref]['file'];paths += [raw/(name+'.native'),raw/name]
 run([V/'compare','layout','compute' if info['compute'] else 'graphics',*paths],key+'.layout.log')
assert set(metas)=={x['state']['permutation_hash'] for x in metas.values()}
run([sys.executable,R/'scripts/t235_make_package.py',G,O/'package'],'packager.log')
(O/'package/provenance.json').write_text(json.dumps(dict(scope='Captured native89 keys/profile with verified PC bb324005 stages; partial closure only',files=origins),indent=2))
# Rebuild the effective89 reader, with exact package cardinality and all excluded-key fallbacks.
s=(R/'tests/t1102/reader.cpp').read_text().replace('!=350','!='+str(len(origins))).replace('PASS 350 native files','PASS '+str(len(origins))+' native files')
checks='\n'.join(' { auto p=std::filesystem::path("/writable/'+k+'");if(T235::Select(p)!=p)throw std::runtime_error("excluded fallback");}' for k in excluded)
s=s.replace('std::cout<<',checks+'\n std::cout<<');(O/'reader.cpp').write_text(s)
build=json.loads((R/'out/t1102/reader-build.json').read_text());cmd=build['compile'][:];cmd[cmd.index('-c')+1]=str(O/'reader.cpp');cmd[cmd.index('-o')+1]=str(O/'reader.o');cmd[cmd.index('-MF')+1]=str(O/'reader.d')
link=[str(O/'reader.o') if x==str(R/'out/t1102/reader.o') else x for x in build['link']];link[link.index('-o')+1]=str(O/'reader')
for args,log in [(cmd,'reader-compile.log'),(link,'reader-link.log')]:
 p=subprocess.run(args,cwd=build['cwd'],env=ENV,text=True,capture_output=True);(O/log).write_text(p.stdout+p.stderr);assert p.returncode==0,log
run([O/'reader',O/'package'],'consumer.log')
assert all(sha(O/'package'/k)==v['sha256'] for k,v in origins.items())
assert all(sha(N/k)==v for k,v in native['native_files'].items())
manifest=dict(task='T1113 (paquete mixto PC 89)',destination=baseline,verification_commit='e991053ba2a1a6d295fe3b67693f88b28717a076',verification_sha256=sha(V/'result.json'),verifier_sha256=sha(V/'compare'),decoder_sha256=sha(D),files=origins,selected=selected,excluded=excluded,metas=list(metas.values()),keys=keys,functional_equivalence=True,individual_binary_roundtrip=True,inactive_historical_bytes_equal=False,consumer_effective89=True,excluded_fallback=True,GPU_validated=False,FTP=False)
(O/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(O/'reader-build.json').write_text(json.dumps(dict(compile=cmd,link=link,cwd=build['cwd']),indent=2))
print('PASS',len(keys),'keys',len(metas),'metadata',len(list(G.glob('*.spv'))),'SPIR-V',len(origins),'native files')
