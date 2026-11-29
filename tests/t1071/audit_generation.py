"""Check producer output envelopes, real profile, meta478 roundtrip and SPIR-V framing."""
from pathlib import Path
import argparse,json,os,struct,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t985'))
from capture_input import sha,require
p=argparse.ArgumentParser();p.add_argument('--generation',type=Path,required=True);p.add_argument('--prepared',type=Path,required=True);p.add_argument('--binding',type=Path,required=True);p.add_argument('--decoder',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=False,parents=True)
b=json.loads(a.binding.read_text());build_hash=14695981039346656037
for v in ('phase0-v1-'+b['build'].encode().hex()).encode():build_hash=((build_hash^v)*1099511628211)&((1<<64)-1)
payloads={}
for f in a.generation.iterdir():
 data=f.read_bytes();require(data[:65]==b['cache_identity'].encode()+bytes(1),'cache envelope');length,build=struct.unpack('<QQ',data[72:88]);require(length==len(data)-88 and build==build_hash,'build/size envelope');payloads[f.name]=data[88:]
require(payloads['profile.bin']==(a.prepared/'profile.raw').read_bytes(),'real profile mismatch')
meta=next(data for name,data in payloads.items() if name.endswith('.meta'));(a.out/'meta478').write_bytes(meta)
x=subprocess.run([str(a.decoder),'meta',str(a.out/'meta478')],text=True,capture_output=True,env=dict(os.environ,XDG_DATA_HOME=str(a.out)));(a.out/'meta-decode.log').write_text(x.stdout+x.stderr);require(x.returncode==0,'generated serializer478 roundtrip')
spv=next(data for name,data in payloads.items() if name.endswith('.spv'));words=struct.unpack('<'+'I'*(len(spv)//4),spv);require(words[0]==0x07230203 and words[4]==0 and words[3]>0,'SPIR-V header');cursor=5;instructions=0
while cursor<len(words):
 count=words[cursor]>>16;require(count and cursor+count<=len(words),'SPIR-V instruction framing');cursor+=count;instructions+=1
require(cursor==len(words),'SPIR-V trailing words')
result=dict(status='PASS',envelopes=True,real_profile_exact=True,meta478_roundtrip=True,SPIRV_words=len(words),SPIRV_instructions=instructions,SPIRV_framing=True,SPIRV_semantic_validation=False,GPU_validation=False,package=False,files={f.name:sha(f) for f in a.generation.iterdir()})
(a.out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
