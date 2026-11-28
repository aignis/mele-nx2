"""Build isolated candidate objects; prove original source matches exact NRO70 inputs."""
from pathlib import Path
import struct,sys,subprocess,json,hashlib,concurrent.futures,collections
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t796'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sections(p):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];size,n,names=struct.unpack_from('<HHH',b,58)
 headers=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size) for i in range(n)]
 h=headers[names];strings=b[h[4]:h[4]+h[5]]
 return {strings[h[0]:].split(b'\0')[0].decode():b[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}
PREVIOUS={}
PREVIOUS_SOURCES={}
def one(data):
 src=Path(data['input']);obj=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects')/(src.stem+'.o')
 assert sha(src)==data['input_sha256']
 control=OUT/'control-objects'/(src.stem+'.o');candidate=OUT/'switch-objects'/(src.stem+'.o')
 cmd=['/usr/bin/clang-19','--target=aarch64-none-elf','-march=armv8.5-a','-c']
 for source,target in [(src,control),(Path(data['output']),candidate)]:
  cached=PREVIOUS.get(src.stem,{})
  valid=target.exists() and (target==control or PREVIOUS_SOURCES.get(src.name)==data['output_sha256'] and sha(target)==cached.get('candidate_sha256'))
  if not valid:subprocess.run(cmd+[str(source),'-o',str(target)],check=True,capture_output=True)
 original=sections(obj);rebuilt=sections(control)
 assert original['.text']==rebuilt['.text'],str(obj)+' text mismatch'
 assert original['.me1.cpuabi']==rebuilt['.me1.cpuabi']==sections(candidate)['.me1.cpuabi'],str(obj)+' ABI mismatch'
 # Relocation offsets/types and their symbol names must also agree.
 def relocs(secs):
  sym=secs['.symtab'];strings=secs['.strtab'];res=[]
  for sec,b in secs.items():
   if not sec.startswith('.rela') or sec.startswith('.rela.debug'):continue
   for i in range(0,len(b),24):
    off,info,add=struct.unpack_from('<QQq',b,i);idx=info>>32
    nameoff=struct.unpack_from('<I',sym,idx*24)[0];name=strings[nameoff:strings.find(b'\0',nameoff)].decode()
    res.append((sec,off,info&0xffffffff,name,add))
  return res
 assert relocs(original)==relocs(rebuilt),str(obj)+' relocation mismatch'
 # Scan machine loads potentially reading context PF by unsigned offset, including wide loads.
 reads=[]
 for offset,(ins,) in enumerate(struct.iter_unpack('<I',original['.text'])):
  if (ins&0x3b400000)==0x39400000:
   width=1<<(ins>>30);imm=((ins>>10)&4095)*width
   if imm<=156<imm+width:reads.append({'offset':offset*4,'base':(ins>>5)&31,'word':hex(ins),'width':width})
 return {'name':src.stem,'original_object':str(obj),'original_sha256':sha(obj),'control_sha256':sha(control),'candidate':str(candidate),'candidate_sha256':sha(candidate),'text_and_relocations_equal':True,'pf_offset_loads':reads,'templates_removed':len(data['deletions'])}
if __name__=='__main__':
 data=json.loads((OUT/'corpus-manifest.json').read_text())
 if (OUT/'objects-first.json').exists():PREVIOUS={r['name']:r for r in json.loads((OUT/'objects-first.json').read_text())}
 if (OUT/'corpus-manifest-first.json').exists():PREVIOUS_SOURCES={r['name']:r['output_sha256'] for r in json.loads((OUT/'corpus-manifest-first.json').read_text())}
 for name in ['control-objects','switch-objects']:(OUT/name).mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(one,data))
 (OUT/'objects.json').write_text(json.dumps(results,indent=2))
 # Preserve exact response ordering, including every non-code input, from NRO70.
 rsp=Path('/home/icasula/e2-t735-nro70-audio-observable/out/70-audio-observable-ME1-objects-lift-elf.rsp')
 paths=rsp.read_text().splitlines();byname={Path(x['original_object']).name:x['candidate'] for x in results}
 retained=[{'path':p,'sha256':sha(Path(p))} for p in paths if Path(p).name not in byname]
 assert len(paths)==466 and len(results)==460 and len(retained)==6
 assert {Path(p['path']).name for p in retained}=={'code_185.o','code_212.o','code_426.o','code_463.o','code_464.o','guest_modules_synth.o'}
 (OUT/'retained-inputs.json').write_text(json.dumps(retained,indent=2))
 (OUT/'switch-corpus.rsp').write_text(''.join(byname.get(Path(p).name,p)+'\n' for p in paths))
 (OUT/'build.json').write_text(json.dumps({'compiler':subprocess.check_output(['/usr/bin/clang-19','--version'],text=True),'flags':['--target=aarch64-none-elf','-march=armv8.5-a'],'source_rsp':str(rsp),'source_rsp_sha256':sha(rsp),'objects':len(results),'pf_offset_loads':sum(len(x['pf_offset_loads']) for x in results)},indent=2))
 print('Switch build PASS',len(results))
