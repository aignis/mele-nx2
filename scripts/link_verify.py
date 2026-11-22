#!/usr/bin/env python3
"""Snapshot current link inputs, validate map/rsp and compare ELF to NRO.
Run on WSL so /mnt and /opt paths from GNU ld map resolve without translation.
A snapshot is not proof of link-time object bytes: freeze/hash inputs during link.
"""
import argparse, hashlib, json, mmap, re, shlex, struct, sys
from pathlib import Path
import check_nro
import patch_replay_libgcc

def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def identity(p):
 p=p.resolve(strict=True); return {'path':str(p),'bytes':p.stat().st_size,'sha256':digest(p)}

def parse_rsp(p):
 words=shlex.split(p.read_text(encoding='utf8'),posix=True)
 if not words: raise ValueError('empty response file')
 if any(not x.endswith('.o') for x in words): raise ValueError('rsp must contain only explicit object paths')
 if len(words)!=len(set(words)):raise ValueError('duplicate rsp path')
 return words

def compare(elf,nro,patch):
 d=bytearray(elf.read_bytes())
 if d[:6]!=b'\x7fELF\x02\x01':raise ValueError('not ELF64 little endian')
 if patch=='libgcc':d=patch_replay_libgcc.patch(d)
 n=nro.open('rb'); mm=mmap.mmap(n.fileno(),0,access=mmap.ACCESS_READ)
 try:
  size,segs,_=check_nro._read_nro(mm)
  if len(segs)!=3:raise ValueError('expected 3 NRO segments')
  phoff=struct.unpack_from('<Q',d,32)[0]; entsize,num=struct.unpack_from('<HH',d,54)
  if entsize!=56:raise ValueError('unexpected ELF phdr size')
  loads=[]
  for i in range(num):
   typ,flags,off,vaddr,_,filesz,memsz,_=struct.unpack_from('<IIQQQQQQ',d,phoff+i*entsize)
   if typ==1:loads.append((vaddr,off,filesz,memsz,flags))
  if len(loads)!=3:raise ValueError('expected 3 PT_LOADs')
  results=[]
  for (vaddr,off,filesz,memsz,flags),seg in zip(loads,segs):
   noff,nsize=seg
   if noff!=vaddr or filesz>nsize or off+filesz>len(d) or noff+nsize>size:raise ValueError('segment layout mismatch')
   start=128 if vaddr==0 else 0
   if vaddr==0 and memoryview(d)[off:off+16]!=memoryview(mm)[noff:noff+16]:raise ValueError('ELF/NRO entry prefix mismatch')
   if memoryview(d)[off+start:off+filesz]!=memoryview(mm)[noff+start:noff+filesz]:raise ValueError('undeclared ELF/NRO content difference in segment '+hex(vaddr))
   if any(mm[noff+filesz:noff+nsize]):raise ValueError('nonzero segment padding '+hex(vaddr))
   results.append({'vaddr':vaddr,'file_bytes':filesz,'nro_bytes':nsize,'elf_offset':off,'flags':flags,'excluded_nro_header_range':[16,128] if start else None})
  return {'segments':results,'nro_header_exclusion':'[16,128) only; separately parsed by check_nro','patch_policy':patch,'nro_total_bytes':len(mm),'nro_image_bytes':size,'asset_region':'not compared with ELF; separately hashed as part of NRO'}
 finally:mm.close();n.close()

def main():
 p=argparse.ArgumentParser();p.add_argument('--elf',type=Path,required=True);p.add_argument('--nro',type=Path,required=True);p.add_argument('--map',type=Path,required=True);p.add_argument('--rsp',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--patch',choices=['libgcc','none'],required=True);p.add_argument('--expect',type=Path);p.add_argument('--baseline-code',type=Path);p.add_argument('--allow-substitution',action='append',default=[]);a=p.parse_args()
 rsp=parse_rsp(a.rsp);text=a.map.read_text(encoding='utf8',errors='strict');loads=re.findall(r'^LOAD (.+)$',text,re.M);loads=[x.strip() for x in loads if x.strip()!='linker stubs'];
 if not loads:raise ValueError('map has no GNU ld LOAD records')
 if any(loads.count(x)!=1 for x in rsp):raise ValueError('rsp objects do not match map LOAD entries exactly')
 rsp_set=set(rsp); loaded_codes=[x for x in loads if re.search(r'(^|/)code_\d+\.o$',x)]
 if not set(loaded_codes)<=rsp_set:raise ValueError('map code objects differ from rsp')
 duplicates={Path(x).name for x in rsp if sum(Path(y).name==Path(x).name for y in rsp)>1}
 if duplicates:raise ValueError('duplicate code object names: '+str(sorted(duplicates)))
 resolved=[];cache={}
 for name in loads:
  path=Path(name);path=path if path.is_absolute() else a.map.parent/path
  if str(path) not in cache:cache[str(path)]=identity(path)
  resolved.append({'map_name':name,**cache[str(path)]})
 substitutions=[]
 if a.baseline_code:
  baseline=json.loads(a.baseline_code.read_text()); ref={x['name']:x['sha256'] for x in baseline['files']};
  for obj in resolved:
   name=Path(obj['map_name']).name
   if name in ref and obj['sha256']!=ref[name]:substitutions.append({'name':name,'path':obj['path'],'expected_baseline_sha256':ref[name],'sha256':obj['sha256']})
  unapproved=[x['name'] for x in substitutions if x['name'] not in a.allow_substitution]
  if unapproved:raise ValueError('unapproved code substitutions: '+str(unapproved))
 report={'status':'PASS','scope':'current object/archive hashes; map LOAD and rsp paths, not proof of bytes at link time','elf':identity(a.elf),'nro':identity(a.nro),'map':identity(a.map),'rsp':identity(a.rsp),'tool':identity(Path(__file__)),'patch_script':identity(Path(patch_replay_libgcc.__file__)),'nro_reader':identity(Path(check_nro.__file__)),'loaded_inputs':resolved,'code_substitutions':substitutions,'segment_comparison':compare(a.elf,a.nro,a.patch)}
 findings=check_nro.check_nro(str(a.nro));bad=[x.name+': '+x.detail for x in findings if x.verdict=='FAIL']
 if bad:raise ValueError('NRO structural validation failed: '+str(bad))
 report['nro_checks']=[{'name':x.name,'verdict':x.verdict,'detail':x.detail} for x in findings]
 if a.expect:
  expected=json.loads(a.expect.read_text());
  for key in ('elf','nro','map','rsp','loaded_inputs'):
   if report[key]!=expected[key]:raise ValueError('snapshot mismatch: '+key)
 a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print('PASS loads=%d code=%d substitutions=%d segments=3' %(len(loads),len(rsp),len(substitutions)))
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,struct.error,KeyError) as e:print('FAIL:',e,file=sys.stderr);sys.exit(1)

