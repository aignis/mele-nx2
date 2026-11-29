"""Package console-origin 89 cache unchanged; never claim PC generation parity."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
p=Path(__file__).resolve().parents[2];s=Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid')
a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);o=a.parse_args().out;o.mkdir(parents=True,exist_ok=False)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
(o/'userdata').mkdir();env=dict(os.environ,XDG_DATA_HOME=str(o/'userdata'))
def run(args,log,cwd=p):
 r=subprocess.run(list(map(str,args)),env=env,cwd=cwd,text=True,capture_output=True);log.write_text(r.stdout+r.stderr)
 if r.returncode:raise RuntimeError(str(log))
 return r.stdout
native={f.name:sha(f) for f in s.iterdir() if f.is_file() and (f.suffix in ['.key','.meta','.spv'] or f.name=='profile.bin')}
assert len(native)==350 and len(list(s.glob('*.key')))==87 and len(list(s.glob('*.meta')))==len(list(s.glob('*.spv')))==131
col=json.loads((s.parent/'manifest.sha256.json').read_text());col={Path(x['local']).name:x for x in col['files']}
assert all(col[name]['sha256']==h and col[name]['bytes']==(s/name).stat().st_size for name,h in native.items())
# Existing packager excludes vkpc.bin and collection manifests by contract.
run([sys.executable,p/'scripts/t235_make_package.py',s,o/'package'],o/'packager.log')
assert {f.name:sha(f) for f in (o/'package').iterdir() if f.name in native}==native
baseline=json.loads((p/'out/t1084/delivery.json').read_text());assert all((s/n).read_bytes()[:65].rstrip(b'\0').decode()==baseline['identity'] for n in native)
assert (s/'profile.bin').read_bytes()==(p/'out/t1084/package/profile.bin').read_bytes()
# Bind host reader to the same effective89 headers and linking inputs as the proven compute consumer.
build=json.loads((p/'out/t1090-compute89-final/tool/build.json').read_text());oldtool=p/'out/t1090-compute89-final/tool';cmd=build['compile'][:];cmd[cmd.index('-c')+1]=str(p/'tests/t1102/reader.cpp');cmd[cmd.index('-o')+1]=str(o/'reader.o');cmd[cmd.index('-MF')+1]=str(o/'reader.d')
link=[str(o/'reader.o') if x==str(oldtool/'tool.o') else x for x in build['link']];link[link.index('-o')+1]=str(o/'reader')
run(cmd,o/'reader-compile.log',build['cwd']);run(link,o/'reader-link.log',build['cwd']);run([o/'reader',o/'package'],o/'consumer.log')
decoder=p/'out/t1078/decoder-final/decode';metas={};keys={}
for name in sorted(native):
 if not name.endswith(('.key','.meta')):continue
 f=o/'package'/name;raw=o/'raw';raw.write_bytes(f.read_bytes()[88:]);data=json.loads(run([decoder,'key' if f.suffix=='.key' else 'meta',raw],o/(name+'.decode.log')).splitlines()[0])
 if f.suffix=='.meta':
  assert name==f"0x{data['permutation_hash']:016x}.meta"
  spv=f"0x{data['program_hash']:016x}_{data['permutation_index']}.spv";assert spv in native
  metas[data['permutation_hash']]=dict(file=name,SPIRV=spv,state=data)
 else:keys[name]=data
for name,key in keys.items():
 assert all(ref==0 or ref in metas for ref in key['references'])
 if key['compute']:assert name==f"c_0x{key['references'][0]:016x}.key"
# Preserve byte-different native metadata, compare by filename against every current PC output.
pc={};conflicts=[]
for folder in (p/'out/t1090-final').glob('shader-input-*/generation'):
 for f in folder.glob('*.meta'):
  if f.name in pc and pc[f.name]!=sha(f):conflicts.append(f.name)
  pc[f.name]=sha(f)
assert not conflicts
compared=[dict(file=n,native_sha256=native[n],PC_sha256=pc[n],equal=native[n]==pc[n]) for n in sorted(native) if n.endswith('.meta') and n in pc]
different=[x for x in compared if not x['equal']]
assert len(different)==91, len(different)
manifest=dict(task='T1102 (control origen consola)',origin='console native89 cache; not full PC production',destination_build=baseline['build'],identity=baseline['identity'],NRO_sha256='bd5ab021eb67efcd8fffcc4fcf769b7b8c7a9083bc8139a101728e021b067b5e',native_files=native,keys=keys,metadata=list(metas.values()),strict_roundtrip=True,consumer_accepted=350,consumer_header_sha256=sha(Path('/home/icasula/e2-t1062-nro89/out/t1059/tree/t235_shader_package.h')),reader_sha256=sha(o/'reader'),decoder_sha256=sha(decoder),metadata_comparison=compared,producer_blocker=dict(count=91,reason='native metadata differs from PC output; originals preserved, no replacement or normalization',files=different),excluded=['vkpc.bin','collection manifests','old','duplicate collection copies'],FTP=False,GPU_validated=False)
assert native=={n:sha(s/n) for n in native}
(o/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(o/'reader-build.json').write_text(json.dumps(dict(compile=cmd,link=link,cwd=build['cwd']),indent=2)+'\n')
print('PASS 350 native files;87 keys;131 metadata/SPIRV pairs; strict roundtrip/reference closure;91 metadata differences preserved')
