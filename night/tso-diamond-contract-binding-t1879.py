from pathlib import Path
import json,shlex,hashlib,struct,importlib.util,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';D=O/'tso-diamond-contract';p=O/'tso-diamond-contract.json';j=json.loads(p.read_text());rsp=R/'out/133-savedata-names-prepared/corpus.rsp';print('RSP',rsp.exists())
if rsp.exists():
 paths=shlex.split(rsp.read_text());lookup={Path(x).name:Path(x) for x in paths};print('OBJECT_PATH_EXAMPLE',str(next(iter(lookup.values()))));j['corpus_rsp']={'path':str(rsp.relative_to(R)),'sha256':hashlib.sha256(rsp.read_bytes()).hexdigest(),'objects':len(paths)}
 spec=importlib.util.spec_from_file_location('prior',R/'out/barriers133/context-exclusivity/analyze_barriers133.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);ranges,_=m.parse_map_corpus_and_dispatch(m.MAP_PATH);elf=m.ELF_PATH.read_bytes();s,_,_=m.parse_elf_structure(elf);off=s[4]-s[3];proof=[]
 for key,ex in j['samples'].items():
  obj=lookup.get(ex['object']);rec={'group':key,'object':ex['object'],'path':str(obj),'exists':bool(obj and obj.exists())}
  if rec['exists']:
   raw=obj.read_bytes();rec['sha256']=hashlib.sha256(raw).hexdigest();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw);secs=[struct.unpack_from('<IIQQQQIIQQ',raw,h[6]+i*h[11]) for i in range(h[12])];ns=secs[h[13]];names=raw[ns[4]:ns[4]+ns[5]];text=next(s for s in secs if names[s[0]:names.index(0,s[0])]==b'.text');a=int(ex['dmb_va'],16);lo,hi,name=next(x for x in ranges if x[0]<=a<x[1] and x[2]==ex['object']);delta=a-lo;rec['object_text_offset']=delta;rec['dmb_bytes_match_final']=raw[text[4]+delta:text[4]+delta+4]==elf[off+a:off+a+4];assert rec['dmb_bytes_match_final']
  proof.append(rec)
 j['sample_object_binding']=proof;print('SAMPLE_BINDING',[(x['group'],x['exists'],x.get('dmb_bytes_match_final')) for x in proof])
 # One small targeted listing; all groups remain linked by raw encodings/site table.
 ex=j['samples']['load_8B'];a=int(ex['dmb_va'],16);out=subprocess.check_output([m.OBJDUMP,'-d',f'--start-address={a-24}',f'--stop-address={a+32}',str(m.ELF_PATH)],text=True);(D/'effective-sample-load8.txt').write_text(out)
j['evidence']={str(x.relative_to(R)):{'sha256':hashlib.sha256(x.read_bytes()).hexdigest(),'bytes':x.stat().st_size} for x in D.iterdir() if x.is_file()};p.write_text(json.dumps(j,indent=2)+'\n')
