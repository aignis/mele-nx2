import os
"""Expanded Thor-only layout over T1964; corpus, savedata and guards retained."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,importlib.util,collections
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');T=Path('/tmp/me1-build/t1966');C=subprocess.check_output(['git','-C',str(R),'rev-parse',sys.argv[1]],text=True).strip()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
T.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
assert not (O/'game-attempt.launched').exists(), 'preserve completed/ongoing attempt; select a fresh T1966_PACKAGE'
base=R/'out/t1964-thor-console-load/manifest.json';m=json.loads(base.read_text());cmd=m['link_command'][:]
expected={x['path']:x['sha256'] for x in m['retained_inputs']+m['new_objects']};expected[m['savedata_archive']['path']]=m['savedata_archive']['sha256'];retained=[]
for p in cmd:
 if p.endswith(('.o','.a')):
  assert sha(p)==expected[p],p
  retained.append(dict(path=p,sha256=sha(p)))
wrapper=T/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1917/compile_with_receipt.py']))
spec=importlib.util.spec_from_file_location('receipt',wrapper);rw=importlib.util.module_from_spec(spec);spec.loader.exec_module(rw)
objects=[]
for name in ['main','heap_probe','lift_heap','task_probe','sw_libc_shims','lift_guest_arena']:
 src=W/'scripts/t1966'/(name+'.c');obj=T/(name+'.o');dep=obj.with_suffix('.d');headers=[('scripts/t1966/witness.h',str(W/'scripts/t1966/witness.h')),('scripts/t1966/decode.h',str(W/'scripts/t1966/decode.h'))] if name=='main' else [('scripts/t1966/heap_abi.h',str(W/'scripts/t1966/heap_abi.h'))]
 if name in ['main','sw_libc_shims','lift_guest_arena']:
  headers=[]
  plan=json.loads((R/('out/t1931-thor133/'+name+'-plan.json')).read_text());cc=plan['command'][:];cc[cc.index(plan['source'])]=str(src);cc[cc.index('-o')+1]=str(obj)
  for x in plan['inputs']:
   if x['local_path']!=plan['source']:assert sha(x['local_path'])==x['sha256'];headers.append((('scripts/t1966/lift_guest_arena.h' if Path(x['local_path']).name=='lift_guest_arena.h' else x['git_path']),str(W/'scripts/t1966/lift_guest_arena.h' if Path(x['local_path']).name=='lift_guest_arena.h' else W/x['git_path'])))
 elif name=='lift_heap':
  plan=json.loads((R/'out/t1931-thor133/lift_heap-plan.json').read_text());cc=plan['command'][:];cc[cc.index(plan['source'])]=str(src);cc[cc.index('-o')+1]=str(obj);cc+=['-I'+str(W/'scripts/t1966')]
  headers=[('scripts/t1966/'+Path(x['local_path']).name,str(W/'scripts/t1966'/Path(x['local_path']).name)) for x in plan['inputs'] if x['local_path']!=plan['source']]
 else:cc=['aarch64-linux-gnu-gcc','-pthread','-O2','-g','-c',str(src),'-o',str(obj)]
 if name=='heap_probe':headers.append(('scripts/t1966/owners.h',str(W/'scripts/t1966/owners.h')))
 cc+=['-ffixed-x26','-ffixed-x28'] if name in ['heap_probe','task_probe'] else []
 cc[1:1]=['-I'+str(W/'scripts/t1966'),'-DME1_HOST_BENCH']
 if name=='main':headers += [('scripts/t1966/'+n,str(W/'scripts/t1966'/n)) for n in ['witness.h','decode.h']]
 cc+=['-MMD','-MF',str(dep)]
 rec,rc,out,err=rw.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'-receipt.json')),command=cc,source_repo=str(R),source_commit=C,sources=[('scripts/t1966/'+name+'.c',str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R));(O/(name+'-build.log')).write_text(out+err);assert rc==0,err
 for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
 dest=O/obj.name;shutil.copyfile(obj,dest);old=next((p for p in cmd if Path(p).name==obj.name),None)
 if old:cmd[cmd.index(old)]=str(dest)
 else:cmd.insert(cmd.index('-o'),str(dest))
 objects.append(dict(path=str(dest),sha256=sha(dest),receipt=name+'-receipt.json'))
binary=O/'lift-host-thor133-t1966';cmd[cmd.index('-o')+1]=str(binary);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
wraps=['lift_heap_free','lift_heap_malloc','lift_heap_calloc','lift_heap_realloc','lift_heap_memalign','lift_heap_dispatch','lift_fast_heap_malloc','lift_fast_heap_calloc','lift_fast_heap_realloc'];cmd+=['-Wl,--wrap='+x for x in wraps]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
public=list(m['provider_counts']);counts=collections.Counter();p=subprocess.Popen(['aarch64-linux-gnu-nm','--defined-only',str(binary)],stdout=subprocess.PIPE,text=True)
for line in p.stdout:
 a=line.split()
 if len(a)>=3 and a[-1] in public and a[-2]=='T':counts[a[-1]]+=1
assert p.wait()==0 and all(counts[n]==1 for n in public),counts
def find_probe(binary):
 p=subprocess.Popen(['aarch64-linux-gnu-nm',str(binary)],stdout=subprocess.PIPE,text=True);matches=[line.split() for line in p.stdout if line.rstrip().endswith(' L_fn_0xcab110_loc_0xcb0efa')];assert p.wait()==0 and len(matches)==1
 success=int(matches[0][0],16);addr=success+0x11c
 # Ret site byte pattern was independently disassembled from exact T1943.
 import struct
 b=binary.read_bytes();phoff=struct.unpack_from('<Q',b,32)[0];ents,n=struct.unpack_from('<HH',b,54)
 def read(va):
  for i in range(n):
   typ,flags,off,vaddr,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,phoff+i*ents)
   if typ==1 and vaddr<=va< vaddr+fs:return struct.unpack_from('<I',b,off+va-vaddr)[0]
  raise AssertionError('unmapped PC')
 assert read(success)==0x52800033 and read(addr-4)==0xd500401f and read(addr)==0xf87a6b90 and read(addr+4)==0x9100235a
 return dict(success_symbol=matches[0][-1],success_host_pc=hex(success),guest_ret='0xcb0f20',host_pc=hex(addr),original='f87a6b90',method='BRK; SIGTRAP emulates LDR X16,[X28,X26]; other registers and NZCV preserved')
record=dict(task='T1966',status='LINKED_NOT_RUN',source_commit=C,baseline_manifest_sha256=sha(base),binary=dict(path=str(binary),sha256=sha(binary),bytes=binary.stat().st_size),link_command=cmd,retained_inputs=retained,new_objects=objects,corpus=m['corpus'],tables133=m['tables133'],provider_substitutions=m['provider_substitutions'],savedata_archive=m['savedata_archive'],provider_counts=dict(counts),scope='Console-save working copy and CROSS-only input; no renderer/sampling/NRO',historical_provenance='PARTIAL_RETAINED_BY_HASH',claims=dict(Normandy=False,restored=False))
record['ret_probe']=find_probe(binary)
# Bind every extra site to this exact linked symbol and baseline instruction.
import struct
b=binary.read_bytes();phoff=struct.unpack_from('<Q',b,32)[0];ents,n=struct.unpack_from('<HH',b,54)
def word(va):
 for i in range(n):
  typ,flags,off,vaddr,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,phoff+i*ents)
  if typ==1 and vaddr<=va<vaddr+fs:return struct.unpack_from('<I',b,off+va-vaddr)[0]
 raise AssertionError('unmapped')
symbols={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(binary)],text=True).splitlines() if len(x.split())==3}
record['application_probes']=[]
for gpc,expected in [(0xcab1ce,None),(0xcb0364,0xd28d3510),(0xcb0384,0xd2951010),(0xcb0411,0xaa1903f0),(0xcb0428,0xaa0f03f0),(0xcb0500,0xaa0f03f0),(0xcb0af2,None)]:
 symbol='L_fn_0xcab110_loc_'+hex(gpc);va=symbols[symbol];op=word(va)
 assert expected is None or op==expected
 assert (op&0x7f800000)==0x52800000 or (op&0xffe0ffe0)==0xaa0003e0,(symbol,hex(op))
 record['application_probes'].append(dict(symbol=symbol,guest_pc=hex(gpc),host_pc=hex(va),original=hex(op),method='BRK; exact MOVZ or MOV-register emulation; NZCV unchanged'))


record['task_probes']=[]
for symbol,offset,gpc,expected in [('L_fn_0x6dc6c0_loc_0x6dd530',0x288,0x6dd580,0xaa1303f7),('L_fn_0x6de8e0_loc_0x6de8e0',8,0x6de8e1,0xaa1a03f9),('L_fn_0x6de8e0_loc_0x6de8e0',0x10c,0x6de904,0xaa1403f0),('L_fn_0x6de8e0_loc_0x6de9e3',0,0x6de9e3,0xaa1403f0),('L_fn_0x769ae0_loc_0x769ae0',8,0x769ae1,0xaa1a03f9),('L_fn_0x769ae0_loc_0x769cf8',0,0x769cf8,0xaa1403f0)]:
 va=symbols[symbol]+offset;assert word(va)==expected,(symbol,hex(word(va)));record['task_probes'].append(dict(symbol=symbol,offset=offset,guest_pc=hex(gpc),host_pc=hex(va),original=hex(expected)))
start=symbols['L_fn_0x6dc6c0_loc_0x6dd47b'];end=symbols['L_fn_0x6dc6c0_loc_0x6dd4f2'];hits=[v for v in range(start,end,4) if word(v)==0xaa1303f7 and word(v+4)==0xd28e0710];assert len(hits)==1
record['task_probes'].append(dict(symbol='L_fn_0x6dc6c0_loc_0x6dd47b',offset=hits[0]-start,guest_pc='0x6dd4d4',host_pc=hex(hits[0]),original=hex(0xaa1303f7)))
(O/'manifest.json').write_text(json.dumps(record,indent=2)+'\n');print('LINKED',record['binary']['sha256'])
