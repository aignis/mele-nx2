"""Prepare isolated T2438 active stress, no device access."""
from pathlib import Path
import subprocess,os,sys,json,hashlib,copy,shutil,io,tarfile
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2453';B=Path('/tmp/me1-build/t2453');B.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/me1-sw2-da9869',GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'))
from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
save=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
def blob(c,p):return subprocess.check_output(['git','show',c+':'+p])
C=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
S=B/'source';S.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','archive',C,'scripts','runtime']))) as f:f.extractall(S,filter='data')
base=read(R/'out/t2438-f4-thor/thor-manifest.json');old=read(R/'out/t2434/manifest.json')
# T2434 sealed commit's receipt, independently verify it names this corrected witness.
seal=json.loads(blob('8e05834d','metadata/tasks/T2434/result.json'))
assert seal['excluded_only']==dict(pc='0x8f6ad8',event=3)
assert sha(R/'out/t2434/receipts/code_174.o.json')==seal['new_object_receipts']['receipts/code_174.o.json']
assert sha(R/'out/t2434/receipts/witness.json')==seal['new_object_receipts']['receipts/witness.json']
selected={x['path']:x['sha256'] for x in base['retained_inputs']}
for path,h in selected.items():assert sha(path)==h,path
assert sha(base['binary']['path'])==base['binary']['sha256']
repl={};hooks=[]
for row in old['rows']:
 matches=[x for x in selected if Path(x).name==row['name']];assert len(matches)==1
 path=matches[0];assert selected[path]==row['replaced_object']['sha256'],row['name']
 for k in ['source','object','compile_receipt']:assert sha(row[k])==row[k+'_sha256']
 repl[path]=row['object'];hooks.append(row)
assert len(hooks)==60
assert not any(Path(k).name in ['code_124.o','code_139.o','code_369.o'] for k in repl)
assert sha(old['witness']['object'])==old['witness']['object_sha256']
# Frozen source of the actually selected main, not a mutable checkout.
mainrec=read(R/'out/t2048-thor-f1/main.receipt.json');mc=mainrec['sources'][0]['commit']
original=B/'main.original.c';original.write_bytes(blob(mc,'scripts/t2039/main.c'))
assert sha(original)==mainrec['sources'][0]['git_blob_sha256']
for h in mainrec['headers']:
 dst=B/Path(h['git_path']).name;dst.write_bytes(blob(h['commit'],h['git_path']));assert sha(dst)==h['git_blob_sha256']
# Need frozen decode for standalone active semantic reader.
sem=B/'semantic-original.c';sem.write_bytes(blob('8ab29951','scripts/t1984/semantic.c'))
shutil.copyfile(S/'scripts/t2453/integration.h',B/'integration.h')
active=B/'active.h';active.write_text((S/'scripts/t2450/active.h').read_text().replace('2000000','8000000').replace('4000000','16000000').replace('6000000','24000000'))
subprocess.run(['python3',str(S/'scripts/t2453/transform.py'),str(original),str(B/'main.c')],check=True)
# Preserve metadata and reciprocal links but allow changed pawn transform after initial restoration proof.
text=sem.read_text();assert text.count('if(memcmp(saved,applied,24))return 16;')==1
text=text.replace('if(memcmp(saved,applied,24))return 16;','/* Initial saved-transform equality is proved before arming by original reader. */').replace('PASS_TYPED_RESTORATION','PASS_TYPED_ACTIVE')
(B/'semantic-active.c').write_text(text)
for name,source in [('main',B/'main.c'),('semantic-active',B/'semantic-active.c')]:
 obj=O/(name+'.o' if name=='main' else name);dep=B/(name+'.d')
 cmd=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_HOST_REAL_OODLE','-I'+str(B),'-I'+str(S/'runtime/switch/source'),'-I/home/icasula/e2-t1178-hle-thor/runtime/bare','-I'+str(R/'out/codex-imports/final'),'-I'+str(R/'out/pd3-gen'),'-MMD','-MF',str(dep),str(source),'-o',str(obj)]
 cmd+=['-c'] if name=='main' else ['-static']
 # Generated source transformations and all frozen header bytes are explicitly retained in receipt.
 spec=dict(name='T2453-isolated-harness',script=dict(local_path=str(S/'scripts/t2453/transform.py'),repo=str(W),commit=C,git_path='scripts/t2453/transform.py'),inputs=[dict(local_path=str(original)),dict(local_path=str(sem)),dict(local_path=str(S/'scripts/t2453/transform.py')),dict(local_path=str(S/'scripts/t2453/integration.h')),dict(local_path=str(S/'scripts/t2450/active.h'))],outputs=[str(source)],command=['python3',str(S/'scripts/t2453/transform.py'),str(original if name=='main' else sem),str(source)]+([] if name=='main' else ['semantic']))
 headers=[('runtime/switch/source/lift_hle_io.h',str(S/'runtime/switch/source/lift_hle_io.h')),('scripts/t2453/integration.h',str(B/'integration.h'))]+[(h['git_path'],str(B/Path(h['git_path']).name)) for h in mainrec['headers']]
 active_spec=dict(name='T2453-8second-phase',script=dict(local_path=str(S/'scripts/t2453/transform.py'),repo=str(W),commit=C,git_path='scripts/t2453/transform.py'),inputs=[dict(local_path=str(S/'scripts/t2450/active.h'),git_path='scripts/t2450/active.h')],outputs=[str(active)],command=['python3',str(S/'scripts/t2453/transform.py'),str(S/'scripts/t2450/active.h'),str(active),'active'])
 rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=str(W),source_commit=C,generated_sources=[str(source),str(active)],transform_specs=[spec,active_spec],headers=headers)
 (O/(name+'.log')).write_text(out+err);assert rc==0,err[-2500:]
comp=read(R/'out/t2048-thor-f1/main-composition.json')
for path,h in comp['inputs'].items():assert sha(path)==h
combined=O/'main-effective.o';subprocess.run(['aarch64-linux-gnu-gcc','-r',str(O/'main.o'),*[p for p in comp['inputs'] if not p.endswith('/main.o')],'-o',str(combined)],check=True)
oldmain=next(p for p in selected if p.endswith('/main-effective.o'));repl[oldmain]=str(combined)
link=[repl.get(t,t) for t in base['link_command']];elf=O/'thor-active-stress.elf';link[link.index('-o')+1]=str(elf)
link=[('-Wl,-Map,'+str(O/'thor.map')) if t.startswith('-Wl,-Map') else t for t in link];link.append(old['witness']['object'])
p=subprocess.run(link,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2500:]
loads={l[5:].strip() for l in (O/'thor.map').read_text().splitlines() if l.startswith('LOAD ')}
assert set(repl.values())|{old['witness']['object']} <= loads;assert not set(repl)&loads
inputs=[dict(path=repl.get(p,p),sha256=sha(repl.get(p,p)),corpus=x['corpus']) for x in base['retained_inputs'] for p in [x['path']]];inputs.append(dict(path=old['witness']['object'],sha256=sha(old['witness']['object']),corpus=False))
syms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',str(elf)],text=True).splitlines() if len(l.split())==3}
# Relocate existing probes by containing symbol; bytes must still be identical.
oldsyms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',base['binary']['path']],text=True).splitlines() if len(l.split())==3}
import struct
b=elf.read_bytes();ph=struct.unpack_from('<Q',b,32)[0];size,n=struct.unpack_from('<HH',b,54)
def word(v):
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,ph+i*size)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
 raise ValueError(v)
m=copy.deepcopy(base);proof=[]
for x in m['application_probes']+m['task_probes']+[m['ret_probe']]:
 sym=x.get('symbol',x.get('success_symbol'));v=syms[sym]+int(x['host_pc'],16)-oldsyms[sym];assert word(v)==int(x['original'],16),(sym,hex(v))
 x['host_pc']=hex(v)
 if 'success_host_pc' in x:x['success_host_pc']=hex(syms[x['success_symbol']])
 proof.append(dict(symbol=sym,host_pc=hex(v),original=x['original']))
m.update(task='T2453',source_commit=C,status='PREPARED_NOT_RUN',binary=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),retained_inputs=inputs,link_command=link)
save(O/'thor-manifest.json',m);save(O/'probe-proof.json',proof);save(O/'symbols.json',{k:syms[k] for k in ['vo_flips','g_threads','calls','enabled','owner']})
# Actual linked HLE + same post-return observer, without game/image/device.
p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(elf)],env=dict(os.environ,ME1_T2453_SELFTEST='1'),cwd=B,capture_output=True,text=True,timeout=60)
(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stdout[-1000:],p.stderr[-1000:]);assert 'PASS_T2453_EXACT_ELF_HLE_DELIVERY_10_READS' in p.stdout
save(O/'verification.json',dict(task='T2453',status='PASS_PREPARATION_QEMU_NOT_GAME',commit=C,binary=m['binary'],baseline=base['binary'],corrected_witness_commit='8e05834da914b36de4ee25b9df403194b337ceee',hook_objects=60,hook_sites=old['counts'],preserved_final_io_audio={Path(p).name:h for p,h in selected.items() if Path(p).name in ['code_124.o','code_139.o','code_369.o']},retained_inputs=inputs,probes=proof,qemu_stdout=p.stdout,limits=['No Thor/game execution, displacement unobserved','No NRO modification','Inherited inputs conserved by hash, not full provenance','Observer perturbs timing; audio coverage and clean game exit not accredited']))
print('PASS_T2453_PREPARED_QEMU',m['binary'],flush=True)
