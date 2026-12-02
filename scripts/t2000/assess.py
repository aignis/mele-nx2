"""Read-only F1a compatibility assessment of the preserved Thor witness."""
from pathlib import Path
import hashlib,json,struct,subprocess,mmap,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2000-thor-f1a';O.mkdir(exist_ok=True)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
class ELF:
 def __init__(self,p,wanted):
  self.f=open(p,'rb');self.b=mmap.mmap(self.f.fileno(),0,access=mmap.ACCESS_READ);b=self.b
  off=struct.unpack_from('<Q',b,40)[0];ent,n=struct.unpack_from('<HH',b,58);self.s=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*ent) for i in range(n)];self.sy={}
  for s in self.s:
   if s[1]!=2:continue
   strings=self.s[s[6]];st=b[strings[4]:strings[4]+strings[5]]
   for pos in range(s[4],s[4]+s[5],s[9]):
    name,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,pos);end=st.find(b'\0',name);nm=st[name:end].decode(errors='replace')
    if nm in wanted:self.sy[nm]=(idx,val)
 def word(self,n,delta):
  i,v=self.sy[n];s=self.s[i];return struct.unpack_from('<I',self.b,s[4]+v-s[3]+delta)[0]
h=read(R/'out/t1988-thor-handoff/handoff.json');m=read(R/'out/t1984-witness-v2/manifest.json');base=R/'out/t1984-witness-v2/lift-host-thor133-t1984';assert sha(base)==h['bank']['binary']['sha256']
probes=[dict(x) for x in m['application_probes']+m['task_probes']];r=m['ret_probe'];probes.append(dict(symbol=r['success_symbol'],host_pc=r['host_pc'],original=r['original']))
wanted={x['symbol'] for x in probes};old=ELF(base,wanted);newpath=R/'out/t1967/corpus-no-profiler.elf';new=ELF(newpath,wanted);results=[]
for x in probes:
 n=x['symbol'];delta=int(x['host_pc'],16)-old.sy[n][1];expect=int(x['original'],16);assert old.word(n,delta)==expect
 got=new.word(n,delta) if n in new.sy else None
 results.append(dict(symbol=n,delta=delta,expected=hex(expect),f1a_word=hex(got) if got is not None else None,compatible=got==expect))
bad=[x for x in results if not x['compatible']]
receipt=dict(task='T2000',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='57a7502b14a08b89e72b9be96d5c92e7d63283e5',scope='Only1.1+1.2; no1.3',status='BLOCKED_WITNESS_RELOCATION' if bad else 'PROBE_WORDS_COMPATIBLE_NOT_EXECUTED',thor_executed=False,FTP=False,probes=results,incompatible_probes=len(bad),baseline=dict(path=str(base),sha256=sha(base)),candidate_corpus=dict(path=str(newpath),sha256=sha(newpath)),prior_restoration=h['preserved_T1984'],limitation='Prior restoration belongs only to preserved T1984, not F1a. Existing build.py reuses symbol-relative offsets and asserts instruction identity; changed words prevent safe reuse of its BRK emulation. No new guest run or restoration PASS claimed.',next='Re-establish guest-PC to host-PC witness mapping and verify emulation semantics before a new Thor run; outside direct adaptation authorization.' if bad else 'Requires further direct adaptation assessment')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['status'],len(bad),'/',len(results))
