"""Clean-link isolated paired dispatch modes and prove complete table mappings."""
from pathlib import Path
import subprocess,json,hashlib,struct,shutil,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2847';base=R/'out/t2814/control';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());save=lambda p,x:Path(p).write_text(json.dumps(x,indent=2)+'\n')
prior=read(base/'receipt.json');oldbridge=next(p for p in prior['selected'] if p.endswith('/dispatch_guest.o'));oldlookup=next(p for p in prior['selected'] if p.endswith('/thor-dispatch_gen.o'))
assert all(sha(p)==h for p,h in prior['selected'].items())

def symbols(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
def reader(p):
 data=Path(p).read_bytes();off=struct.unpack_from('<Q',data,32)[0];ent,n=struct.unpack_from('<HH',data,54);loads=[]
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*ent)
  if typ==1:loads.append((va,fs,pos))
 def get(v,size):
  for va,fs,pos in loads:
   if va<=v and v+size<=va+fs:return data[pos+v-va:pos+v-va+size]
  raise AssertionError('unmapped')
 return get
oldsyms=symbols(base/'thor.elf');oldread=reader(base/'thor.elf');oldrows=[struct.unpack('<QQ',oldread(oldsyms['recomp_dispatch_rows']+16*i,16)) for i in range(75320)];names={v:k for k,v in oldsyms.items() if k.startswith('_fn_0x')}
for mode in ([] if '--mixed-only' in sys.argv else ['off','on']):
 d=O/mode;d.mkdir(exist_ok=True);replacements={oldbridge:str(O/f'thor-{mode}-bridge.o'),oldlookup:str(O/f'thor-{mode}-lookup.o')};cmd=[replacements.get(x,x.replace(str(base),str(d))) for x in prior['command']];selected={replacements.get(p,p):sha(replacements[p]) if p in replacements else h for p,h in prior['selected'].items()}
 with (d/'link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
 loads={x[5:].strip() for x in (d/'thor.map').read_text().splitlines() if x.startswith('LOAD ')};assert set(selected)<=loads and oldbridge not in loads and oldlookup not in loads
 syms=symbols(d/'thor.elf');get=reader(d/'thor.elf');assert struct.unpack('<Q',get(syms['recomp_dispatch_count'],8))[0]==75320
 for i,(key,target) in enumerate(oldrows):assert struct.unpack('<QQ',get(syms['recomp_dispatch_rows']+i*16,16))==(key,syms[names[target]])
 manifest=read(base/'thor-manifest.json');ordered=sorted((v,k) for k,v in oldsyms.items() if k in syms)
 def relocate(pc):
  val=int(pc,16);a,k=max((a,k) for a,k in ordered if a<=val);return hex(syms[k]+val-a)
 proof=[]
 for row in manifest['application_probes']+manifest['task_probes']+[manifest['ret_probe']]:
  original=row['host_pc'];row['host_pc']=relocate(original);assert struct.unpack('<I',get(int(row['host_pc'],16),4))[0]==int(row['original'],16);proof.append(dict(old=original,new=row['host_pc'],word=row['original']))
 manifest['ret_probe']['success_host_pc']=hex(syms[manifest['ret_probe']['success_symbol']]);manifest.update(task='T2847',binary=dict(path=str(d/'thor.elf'),sha256=sha(d/'thor.elf'),bytes=(d/'thor.elf').stat().st_size),link_command=cmd,retained_inputs=[dict(path=p,sha256=h) for p,h in selected.items()]);save(d/'thor-manifest.json',manifest);save(d/'symbols.json',{k:syms[k] for k in ['g_threads','vo_flips']});save(d/'probe-proof.json',proof);save(d/'receipt.json',dict(task='T2847',mode=mode,selected=selected,changes=replacements,command=cmd,sha256=sha(d/'thor.elf')));print('COMPOSE_PASS',mode,flush=True)
# Real final mixed pairs fail closed, regardless of available unrelated providers.
for mode in ['off','on']:
 (O/('mixed-'+mode)).mkdir(exist_ok=True)
 cmd=read(O/mode/'receipt.json')['command'];cmd=[x.replace(f'thor-{mode}-lookup.o',f"thor-{'on' if mode=='off' else 'off'}-lookup.o").replace(str(O/mode),str(O/('mixed-'+mode))) for x in cmd];p=subprocess.run(cmd,capture_output=True,text=True);(O/('mixed-'+mode+'.log')).write_text(p.stdout+p.stderr);assert p.returncode!=0 and ('recomp_lookup_guest_row' if mode=='on' else 'recomp_indirect_row_cache') in p.stderr
save(O/'composition.json',dict(status='PASS',rows=75320,all_keys_and_exact_symbol_targets_preserved=True,mixed_pairs_fail_closed=True,corpus_objects='retained unchanged in original command/map',provenance='New dispatch objects have compile receipts; inherited runtime/corpus retained by hash, no global provenance PASS'))
