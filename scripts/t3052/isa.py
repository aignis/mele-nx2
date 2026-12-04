"""T3052: fail-closed incremental ISA audit, run with WSL Python and a JSON manifest.
Manifest: elf,nro,map,check_nro_log,baseline_map,baseline_audit,
baseline_audit_sha256, baseline_inputs and inputs (map LOAD path -> SHA256).
Both input dictionaries must exhaust their map LOAD files. Changed archives are
compared member-by-member. All changed members are scanned before/after relocation.
"""
from pathlib import Path
import hashlib,json,re,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2041'))
from elf import read
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
AUDIT=Path('/mnt/v/masseffect/me1-sw2/out/133-savedata-names-isa/audit.py')
AUDIT_SHA='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def loads(path):return {x[5:].strip() for x in Path(path).read_text().splitlines() if x.startswith('LOAD ') and x.strip()!='LOAD linker stubs'}
def run(manifest,out):
 c=json.loads(manifest.read_text());out.mkdir(parents=True,exist_ok=True)
 assert sha(AUDIT)==AUDIT_SHA
 assert sha(c['baseline_audit'])==c['baseline_audit_sha256']
 base=json.loads(Path(c['baseline_audit']).read_text());assert base['status'].startswith('PASS'),base['status']
 check=Path(c['check_nro_log']).read_text();assert 'PASS' in check and 'FAIL' not in check
 assert loads(c['map'])==set(c['inputs']), 'candidate LOAD census mismatch'
 assert loads(c['baseline_map'])==set(c['baseline_inputs']), 'baseline LOAD census mismatch'
 for p,h in c['inputs'].items():assert sha(p)==h,p
 # Baseline artifacts may have moved; hashes are inherited from the pinned audit.
 preserved=[];changed=[];oldhash=set(c['baseline_inputs'].values())
 for p,h in c['inputs'].items():
  if h in oldhash:preserved.append(dict(path=p,sha256=h));continue
  if p.endswith('.a'):
   old=c.get('archive_predecessors',{}).get(p);assert old and old in c['baseline_inputs'],p
   assert sha(old)==c['baseline_inputs'][old]
   names=subprocess.check_output([AR,'t',p],text=True).splitlines();assert len(names)==len(set(names)),p
   prior=subprocess.check_output([AR,'t',old],text=True).splitlines();assert len(prior)==len(set(prior)),old
   for name in names:
    data=subprocess.check_output([AR,'p',p,name]);digest=hashlib.sha256(data).hexdigest()
    same=name in prior and data==subprocess.check_output([AR,'p',old,name])
    key=p+'('+name+')'
    if same:preserved.append(dict(path=key,sha256=digest))
    else:
     obj=out/('member-'+str(len(changed))+'.o');obj.write_bytes(data);changed.append((obj,key))
  else:changed.append((Path(p),p))
 elf,sections,_,ph=read(Path(c['elf']));nro=Path(c['nro']).read_bytes();bindings=[]
 for name,s in sections.items():
  if not s[2]&2 or s[1]==8 or not s[5]:continue
  addr,off,size=s[3:6];start=max(addr,0x80)
  if start<addr+size:
   payload=elf[off+start-addr:off+size];assert nro[start:start+len(payload)]==payload,name
   bindings.append(dict(section=name,address=start,bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
 first=next(s for s in sections.values() if s[2]&4 and s[3]==0)
 assert nro[:4]==elf[first[4]:first[4]+4] and nro[0x10:0x14]==b'NRO0'
 lines=Path(c['map']).read_text().splitlines();start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);kept={};section=''
 for i,l in enumerate(lines):
  m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
  if m:section=m[1]
  m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
  if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
 rows=[]
 for index,(obj,key) in enumerate(changed):
  raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[]
  for name,s in ss.items():
   if not s[2]&4 or not s[5] or (key,name) not in kept:continue
   addr,size=kept[(key,name)];assert size==s[5],(key,name,size,s[5])
   p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5])
   patched[s[4]:s[4]+size]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+size];spans.append(dict(section=name,address=addr,bytes=size))
  linked=out/(str(index)+'-linked.o');linked.write_bytes(patched)
  for f,label in [(obj,'input'),(linked,'linked')]:
   result=out/(str(index)+'-'+label+'.json')
   proc=subprocess.run([sys.executable,str(AUDIT),str(f),str(result)],capture_output=True,text=True)
   (out/(str(index)+'-'+label+'.log')).write_text(proc.stdout+proc.stderr);assert proc.returncode==0,key
   a=json.loads(result.read_text());assert not a['prohibited'] and not a['observed_sme_sve'],key
  assert spans or not any(s[2]&4 and s[5] for s in ss.values()),('changed executable not mapped',key)
  rows.append(dict(path=key,sha256=sha(obj),linked_sha256=sha(linked),spans=spans))
 assert [l.strip() for l in lines if 'linker stubs' in l or 'veneer' in l.lower()]==['LOAD linker stubs'],'new veneers need separate audit'
 r=dict(task='T3052',status='PASS_INCREMENTAL_INPUT_AND_LINKED',manifest_sha256=sha(manifest),baseline_audit_sha256=c['baseline_audit_sha256'],auditor_sha256=AUDIT_SHA,elf_sha256=sha(c['elf']),nro_sha256=sha(c['nro']),map_sha256=sha(c['map']),check_nro_log_sha256=sha(c['check_nro_log']),preserved=preserved,changed=rows,bindings=bindings,limits='Inherited ISA depends on pinned baseline audit and exact input hashes. Does not certify provenance, physical execution, or performance. NRO header bytes 0x10..0x7f excluded from ELF binding.')
 # Recheck delivery against concurrent modifications.
 for p,h in c['inputs'].items():assert sha(p)==h,p
 (out/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r['nro_sha256'])
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('usage: isa.py MANIFEST.json OUTPUT_DIRECTORY')
 run(Path(sys.argv[1]),Path(sys.argv[2]))
