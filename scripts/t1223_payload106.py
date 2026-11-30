from pathlib import Path
import json,hashlib,subprocess,re,struct,shlex
R=Path(__file__).resolve().parents[1];O=R/'out/t1223-compose106';B=Path('/home/icasula/e2-t1008-nro84');D=R/'runtime/switch/build-106-lto-runtime-ME1';E=D/'106-lto-runtime-ME1-nx2.elf';BE=B/'runtime/switch/build-84-object-wakes-ME1/84-object-wakes-ME1-nx2.elf';T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def inspect(p):
 data=p.read_bytes();hdr=struct.unpack_from('<16sHHIQQQIHHHHHH',data);loads=[struct.unpack_from('<II6Q',data,hdr[5]+i*hdr[9]) for i in range(hdr[10])];loads=[x for x in loads if x[0]==1]
 syms={}
 for l in subprocess.check_output([T+'nm','-S','--defined-only',str(p)],text=True).splitlines():
  s=l.split()
  if len(s)==4:syms[s[3]]=(int(s[0],16),int(s[1],16),s[2])
 def read(va,n):
  for _,_,off,start,_,fs,_,_ in loads:
   if start<=va and va+n<=start+fs:return data[off+va-start:off+va-start+n]
  raise ValueError((va,n))
 return syms,read
s,read=inspect(E);bs,bread=inspect(BE);roots=json.loads((O/'roots.json').read_text())['symbols'];assert set(roots)<=set(s)
stack={}
for name in ['__nx_exception_stack','__nx_exception_stack_size']:
 assert s[name][1:]==bs[name][1:];stack[name]=dict(base=bs[name],candidate=s[name])
assert s['__nx_exception_stack'][1]==131072 and s['__nx_exception_stack'][0]%16==0
assert read(s['__nx_exception_stack_size'][0],8)==bread(bs['__nx_exception_stack_size'][0],8)==struct.pack('<Q',131072)
stack['explanation']='ld reports provisional LTO symbol size 1024 before codegen; final strong stack symbol and its size value are 131072 exactly as exact84, aligned to 16. No source, declaration, warning or stack policy modified.'
rows=json.loads(Path('/home/icasula/e2-t1234-import-slots/out/t1234/producer-rows.json').read_text())['rows'];address=s['import_slots'][0];assert s['import_slots'][1]==3657*32
for i,row in enumerate(rows):
 v,t,fn,name=struct.unpack('<QQQQ',read(address+i*32,32));assert v==row['vaddr'] and t==row['type'] and fn
 expected=row['name'].encode()+b'\0';assert read(name,len(expected))==expected
assert struct.unpack('<I',read(s['import_slots_len'][0],4))[0]==3657
archives=lambda p:set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',p.read_text()))
a=archives(D/'106-lto-runtime-ME1.map');ba=archives(B/'runtime/switch/build-84-object-wakes-ME1/84-object-wakes-ME1.map');assert a==ba,(a-ba,ba-a)
prior=json.loads((B/'out/t1008/link-command.json').read_text());rsp=Path(next(x.split('=',1)[1] for x in prior['command'] if x.startswith('SWITCH_CORPUS_RSP=')));corpus=[Path(x) for x in shlex.split(rsp.read_text())];assert len(corpus)==466
assert (R/'out/106-lto-runtime-ME1-objects-lift-elf.rsp').read_bytes()==rsp.read_bytes()
obj=json.loads((O/'objects.json').read_text());assert len(obj['replaced'])==50
assembly=json.loads(Path('/home/icasula/e2-t1223-lto/out/t1223-unified/inputs.json').read_text())['unchanged_assembly'];assert all(obj['candidate'][n]==obj['base84'][n] for n in assembly)
log=(O/'run-link.log').read_text();warnings=[x for x in log.splitlines() if 'warning:' in x];assert all('serial compilation' in x or 'size of symbol `__nx_exception_stack' in x or 'NOTE: size discrepancies' in x for x in warnings),warnings
base_receipt=json.loads((B/'out/t1008/delivery.json').read_text());assert sha(B/'dist/84-object-wakes-ME1.nro')==base_receipt['nro']['sha256'];assert sha(BE)==base_receipt['elf']['sha256'];assert sha(rsp)==base_receipt['corpus_rsp_sha256']
certified=json.loads(Path('/home/icasula/e2-t1214-profiler/out/t1214/off/payload.json').read_text())['archives']
for archive in a:assert sha(archive)==certified[archive]
tools=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1223-import-slots/receipt.json').read_text())['tools']
for name in ['gcc','g++','ld','liblto_plugin.so','lto1','lto-wrapper']:
 assert sha(tools[name]['path'])==tools[name]['sha256']
out=dict(status='PASS',toolchain_verified={name:tools[name]['sha256'] for name in ['gcc','g++','ld','liblto_plugin.so','lto1','lto-wrapper']},archives_match_prior_certification=True,exact84_control_verified=True,runtime=obj,roots=dict(count=len(roots),all_present=True),assembly={n:sha(D/n) for n in assembly},archives={p:sha(p) for p in sorted(a)},archive_set_equal84=True,corpus=dict(response=str(rsp),response_sha256=sha(rsp),objects={p.name:sha(p) for p in corpus}),final_import_rows=dict(count=3657,order_types_addresses_names_preserved=True),exception_stack=stack,link_warnings=warnings,elf_sha256=sha(E),nro_sha256=sha(R/'dist/106-lto-runtime-ME1.nro'),map_sha256=sha(D/'106-lto-runtime-ME1.map'),physical='NOT TESTED',promotion=False,FTP=False)
(O/'payload.json').write_text(json.dumps(out,indent=2)+'\n');print('PAYLOAD ROOTS STACK IMPORT_ROWS PASS',flush=True)
