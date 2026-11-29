"""Coherent T1059 input adapter. No corpus, cache merge, renderer or GPU fallback."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,shutil,struct,subprocess,os
V=Path(__file__).resolve().parents[1]/'t1059/validate.py'
spec=importlib.util.spec_from_file_location('t1059_validate',V);reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
def require(ok,why):
 if not ok:raise ValueError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def checked(root,files):
 for name,item in files.items():
  p=(root/name).resolve();require(p.is_relative_to(root.resolve()),'unsafe manifest path')
  require(p.is_file() and p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],'artifact hash: '+name)
def destination(delivery):
 delivery=Path(delivery);root=delivery.parent;d=json.loads(delivery.read_text());checked(root,d['files'])
 require(d['commit']=='b1aba42c29664212d72d11104eee72ca50011daa','destination commit mismatch')
 require(d['task']=='T1062' and d['input']=='7469f700','unsupported destination provenance')
 verification=json.loads((root/'89-input-verification.json').read_text())
 require(sha(root/'package.json')==verification['package_sha256'],'input package identity')
 pkg=json.loads((root/'package.json').read_text());checked(root,pkg['files'])
 require(pkg['commit'].startswith('7469f700'),'capture implementation provenance')
 identity=re.search(r'T8_CACHE_ID "([a-f0-9]{64})"',(root/'89-cache-identity.h').read_text())[1]
 decoder=root/'t985-decode'
 if binding_path:=os.environ.get('T985_DECODER_BINDING'):
  binding=json.loads(Path(binding_path).read_text());decoder=Path(binding['decoder'])
  require(binding['delivery_sha256']==sha(delivery),'decoder destination receipt mismatch')
  require(binding['decoder_sha256']==sha(decoder),'decoder binary mismatch')
  require(binding['source_sha256']==sha(Path(__file__).with_name('decode.cpp')),'decoder source mismatch')
  require(binding['full_vector_equality'] and binding['cursor_equality'],'decoder comparison policy')
 return dict(build=d['identity'],cache=identity,decoder=decoder,profile_bytes=60,delivery_sha256=sha(delivery),fixture=False)
def load(folder,target,run,capture_id):
 require(__debug__,"validator requires Python without -O");folder=Path(folder);require(folder.name==capture_id and re.fullmatch(r'shader-input-[0-9]+',capture_id),'capture_id mismatch');require(int(capture_id.rsplit('-',1)[1])<128,'capture count limit')
 require(run and target['build'] and target['cache'],'explicit destination/run required')
 result=reader.validate(folder,target['decoder'],build=target['build'],run=run)
 raw=(folder/'inputs').read_bytes();r=reader.Reader(raw);require(r.num('I')==1,'capture version')
 build,run_bytes,identity=r.blob(),r.blob(),r.blob();require(identity.decode()==target['cache'],'compiler/cache identity mismatch')
 ph,idx,base=r.num(),r.num(),r.num();code,ud,profile=r.blob(),r.blob(),r.blob()
 require(len(profile)==target['profile_bytes'],'missing or incompatible destination profile')
 require(len(code)+len(ud)+len(profile)+(folder/'meta478').stat().st_size<=1024*1024,'capture byte limit')
 memory={};invalid=set();records=[];total=len(code)+len(ud)+len(profile)+(folder/'meta478').stat().st_size
 for _ in range(r.num()):
  at,kind,valid=r.num(),r.num('I'),r.num('?');data=r.blob();total+=len(data);require(total<=1024*1024,'capture byte limit')
  require(not valid or at+len(data)<=3584*1024**2,'valid address exceeds destination guest arena')
  records.append(dict(address=at,kind=kind,valid=valid,bytes=len(data)))
  for i,v in enumerate(data):
   if valid:memory[at+i]=v
   else:invalid.add(at+i)
 require(base and base+len(code)<=3584*1024**2,'code outside guest arena')
 for i,v in enumerate(code):
  require(base+i not in invalid,'code invalid mapping conflict')
  require(base+i not in memory or memory[base+i]==v,'code/returned value conflict');memory[base+i]=v
 spans=[]
 for at in sorted(memory):
  if spans and at==spans[-1][0]+len(spans[-1][1]):spans[-1][1].append(memory[at])
  else:spans.append((at,bytearray([memory[at]])))
 return dict(result=result,code=code,ud=ud,profile=profile,meta=(folder/'meta478').read_bytes(),spans=spans,base=base,records=records,source=dict(capture_directory=str(folder.resolve()),capture_id=capture_id,build=build.decode(),run=run_bytes.decode(),cache_identity=identity.decode(),inputs_sha256=sha(folder/'inputs'),meta_sha256=sha(folder/'meta478'),delivery_sha256=target.get('delivery_sha256'),fixture=target.get('fixture',False)))
def prepare(folder,target,run,capture_id,out):
 x=load(folder,target,run,capture_id);out=Path(out);require(not out.exists(),'fresh output required');out.mkdir(parents=True)
 for name,key in [('code.bin','code'),('userdata.bin','ud'),('profile.raw','profile'),('meta478','meta')]: (out/name).write_bytes(x[key])
 packed=bytearray();rows=[]
 for at,data in x['spans']:rows.append(f'{at} {len(data)} {len(packed)}\n');packed.extend(data)
 (out/'memory.bin').write_bytes(packed);(out/'ranges.tsv').write_text(''.join(rows));(out/'base.txt').write_text(str(x['base'])+'\n')
 source=x['source']|dict(profile_sha256=hashlib.sha256(x['profile']).hexdigest(),serializer_version=478,records=x['records'],scope='validated coherent input only; no regenerated variant, native.tsv, pipeline key or GPU validation')
 source['files']={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in out.iterdir() if p.is_file()}
 (out/'capture.json').write_text(json.dumps(source,indent=2)+'\n');return source
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--capture-id',required=True);p.add_argument('--run',required=True);p.add_argument('--target-delivery',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();t=destination(a.target_delivery);print(json.dumps(prepare(a.capture,t,a.run,a.capture_id,a.out),indent=2))
