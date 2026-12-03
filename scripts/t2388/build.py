"""Isolated T2388 transform, exact authorized delta gate and Switch compilation."""
from pathlib import Path
import os,subprocess,json,hashlib,concurrent.futures,shutil,sys,re,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2382-t2388-fp-candidate';A=R/'out/t2328-af-variant';B=Path('/tmp/me1-build/t2388-switch')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
def run(c):subprocess.run(c,check=True,stdout=subprocess.DEVNULL)
def win(s):return Path(s.replace('V:\\','/mnt/v/').replace('V:/','/mnt/v/').replace('\\','/'))
os.environ.update(GIT_DIR=str(R/'.git/worktrees/me1-sw2-da9869'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
assert (O/'generation-receipt.json').is_file()
# Bind all transformation and build tools to committed blobs (CRLF checkout allowed).
identity={};commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
for rel in ['tools/macho_asm_to_elf.py','tools/rewrite_flagm2.py','scripts/t2273/tag_abi.py','scripts/t2256/preserve_note.py','scripts/cpu_abi.py','scripts/t1987/compile_with_receipt.py','scripts/t2388/build.py']:
 p=W/rel;blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+rel]);assert p.read_bytes().replace(b'\r\n',b'\n')==blob,rel
 identity[rel]=dict(blob_sha256=hashlib.sha256(blob).hexdigest(),local_sha256=sha(p))
save('tool-identity.json',dict(commit=commit,files=identity))
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
plan=json.loads((R/'out/t2382-fp-corpus-plan/application-plan.json').read_text());cert=json.loads((R/'out/t2382-fp-corpus-plan/census.json').read_text())['selected']
for d in ['elf','sources','objects','compile-receipts']:(O/d).mkdir(exist_ok=False)
B.mkdir(parents=True,exist_ok=False)
sources=sorted((O/'emitted').glob('code_*/*.s'));assert len(sources)==465
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(lambda p:run(['python3',str(W/'tools/macho_asm_to_elf.py'),str(p),str(O/'elf'/p.name)]),sources))
run(['python3',str(W/'tools/rewrite_flagm2.py'),str(O/'elf'),str(O/'noflagm2'),'--entry-stats'])
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(lambda p:run(['python3',str(W/'scripts/t2273/tag_abi.py'),str(p),str(O/'sources'/p.name)]), sorted((O/'noflagm2').glob('*.s'))))
by={}
for r in cert:by.setdefault(r['unit'],[]).append(r)
ledger=[]
for row in plan['objects']:
 name=row['member'];unit=Path(name).stem;ref=win(row['reference_source']);obj=win(row['reference_object']);assert sha(ref)==row['source_sha256'] and sha(obj)==row['object_sha256']
 if unit=='guest_modules_synth':
  shutil.copyfile(ref,O/'sources'/ref.name);shutil.copyfile(obj,O/'objects'/name);continue
 text=ref.read_text();expected=text
 for site in by.get(unit,[]):
  pat=r'(    // 0x'+format(site['pc'],'x')+r':[^\n]*\n)(.*?)(?=    // 0x|\Z)'
  matches=list(re.finditer(pat,expected,re.S));assert len(matches)==1,(unit,site)
  m=matches[0];block=m.group(2)
  for enabled,line in [(site['pf_removed'],'    cset w2, vs\n'),(site['pf_removed'],'    strb w2, [x6, #0x9c]\n'),(site['af_removed'],'    strb wzr, [x6, #0x9d]\n')]:
   if enabled:assert block.count(line)==1,(unit,site,line);block=block.replace(line,'',1)
  expected=expected[:m.start(2)]+block+expected[m.end(2):]
 actual=(O/'sources'/(unit+'.s')).read_text();assert actual==expected,('UNAUTHORIZED_SOURCE_DELTA',unit)
 ledger.append(dict(member=name,authorized_sites=len(by.get(unit,[])),source_changed=actual!=text,source_sha256=sha(O/'sources'/(unit+'.s'))))
assert sum(r['source_changed'] for r in ledger)==93
save('source-delta.json',dict(status='PASS_EXACT_199_SITES',rows=ledger))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
C='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
def compile(row):
 name=row['member'];src=O/'sources'/(Path(name).stem+'.s');dest=O/'objects'/name;ref=win(row['reference_object'])
 if name=='guest_modules_synth.o':return dict(member=name,path=str(dest),sha256=sha(dest),preserved_by_hash=True,source_sha256=sha(src))
 tmp=B/name;receipt=O/'compile-receipts'/(name+'.json');command=[C,'-c','-mcpu=cortex-a78c+crypto',str(src),'-o',str(tmp)]
 rec,rc,out,err=compile_with_receipt(object_path=str(tmp),receipt_path=str(receipt),command=command,generated_sources=[str(src)]);assert rc==0,(name,err[-2000:]);require([tmp]);shutil.copyfile(tmp,dest)
 changed=sha(dest)!=row['object_sha256'];assert changed==(row['authorized']>0),('OBJECT_DELTA',name)
 return dict(member=name,path=str(dest),sha256=sha(dest),source_sha256=sha(src),reference_sha256=row['object_sha256'],changed=changed,compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt))
with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile,plan['objects']))
(O/'corpus.rsp').write_text('\n'.join(r['path'] for r in rows)+'\n')
save('delivery.json',dict(task='T2388',status='PASS_CORPUS_ONLY_COMPLETE_CANDIDATE_GATES_PENDING',generator_commit=plan['generator_commit'],objects=rows,source_delta_sha256=sha(O/'source-delta.json'),generation_sha256=sha(O/'generation-receipt.json'),limits=['No Thor, link, NRO, ISA or performance acceptance','Synthetic object retained by hash'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('PASS 466 objects; 93 changed; 199 sites; synthetic preserved',flush=True)
