from pathlib import Path
import json,struct,gzip,collections,hashlib,datetime,subprocess,os,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';D=O/'dmb-other-classification'
# Wait for bounded targeted-example generator; fail cleanly if still incomplete rather than publish partial.
assert (O/'dmb-other-classification.json').exists(),'generator not finished'
j=json.loads((O/'dmb-other-classification.json').read_text());raw=(R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf').read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',raw);secs=[struct.unpack_from('<IIQQQQIIQQ',raw,h[6]+i*h[11]) for i in range(h[12])];st=secs[h[13]];names=raw[st[4]:st[4]+st[5]]
def cs(b,n):return b[n:b.index(0,n)].decode(errors='replace')
t=next(s for s in secs if cs(names,s[0])=='.text');off=t[4]-t[3]
def w(a):return struct.unpack_from('<I',raw,off+a)[0]
sub=collections.Counter();by=collections.defaultdict(collections.Counter);examples={};vector_mask=0x3f20ffe0
with gzip.open(D/'sites.tsv.gz','rt') as f:
 next(f)
 for ln in f:
  a,cat,obj,fn,word=ln.strip().split('\t');a=int(a,16);q=w(a);k='unresolved_syntax_conserve'
  if ((q==0xd5033bbf and w(a-4)&0xffffffe0==0x36200080 and w(a+8) in (0x14000003,0x14000004)) or (q==0xd50339bf and w(a-8)&0xffffffe0==0x36200080 and w(a+4) in (0x14000003,0x14000004))):k='alternate_tbz_bit4_diamond_shape_conserve'
  elif ((q==0xd5033bbf and (w(a+4)&vector_mask)==0x3c206b80 and not(w(a+4)&0x400000)) or (q==0xd50339bf and (w(a-4)&vector_mask)==0x3c206b80 and (w(a-4)&0x400000))):k='adjacent_SIMD_guest_access_conserve'
  elif q==0xd5033abf:k='ishst_not_scalar_guest_pair_conserve'
  elif cat!='standalone_or_other':k='scalar_guest_access_address_not_accredited_conserve'
  sub[k]+=1;by[cat][k]+=1
  if k not in examples:examples[k]={'va':hex(a),'object':obj,'function':fn,'words_va_minus8_to_plus16':[hex(w(z)) for z in range(a-8,a+20,4)]}
assert sum(sub.values())==126319
pairs=json.loads((D/'local-pairs.json').read_text());entries=[]
for s in secs:
 if s[1]!=2:continue
 strings=secs[s[6]];ss=raw[strings[4]:strings[4]+strings[5]]
 for x in range(s[4],s[4]+s[5],s[9]):
  n,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',raw,x)
  for p in pairs:
   if int(p['first_va'],16)<val<=int(p['second_va'],16) and n:entries.append({'va':hex(val),'name':cs(ss,n),'type':info&15,'bind':info>>4})
j['semantic_subclassification']={'counts':dict(sub),'by_original_category':{k:dict(v) for k,v in by.items()},'examples':examples,'rules':'SIMD detected by V=1 register-offset guest [x28,x16] encoding adjacent to ISH(store)/ISHLD(load). Alternate diamond is TBZ bit4 +16 with any register and expected unconditional branch shape; shape only, fastpath equivalence not certified. Every category conserved.','counts_are_disjoint':True}
j['local_pairs']['symbols_between_or_at_second_barrier']=entries
j['local_pairs']['proof_status']='NOT_CERTIFIED: local register-only pair; global incoming direct/indirect/resume edges unproven, symbols shown as entry warnings rather than proof of reachability.'
j['execution_notes']=['Initial narrow DMB byte filter omitted45 ISHST sites; expanded to all DMB option bytes, final exact reconciliation passes.','Broad file-location search stopped after existing classifier located; no files modified by search.']
(O/'dmb-other-classification.json').write_text(json.dumps(j,indent=2)+'\n');print('SUBCLASS',dict(sub),'ENTRY_WARNINGS',entries)
# Isolated-index publication without changing existing checkout, integration or production files.
repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1877-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
parent='a0282da443114125f831dbb7f897981c686758d9';branches=['e2/t1877-dmb-other-classification','entrega/1877-dmb-other-classification']
identity={'task':'T1877','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_repo':repo,'head':git('rev-parse','HEAD'),'status':git('status','--porcelain'),'integration':git('rev-parse','integration/me1'),'integration_remote':git('ls-remote','origin','refs/heads/integration/me1'),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode(),'vhdx':'Previously unresolved Ubuntu registry BasePath; no shutdown/compact or disk mutation','no_compilation':True}
(O/'dmb-other-classification-identity-t1877.json').write_text(json.dumps(identity,indent=2)+'\n')
for b in branches:
 assert not git('ls-remote','origin','refs/heads/'+b)
 assert subprocess.run(['git','-C',repo,'show-ref','--verify','--quiet','refs/heads/'+b],env=env).returncode==1
git('read-tree',parent)
files=list(D.iterdir())+[O/'dmb-other-classification.json',O/'dmb-other-classification-t1877.py',O/'dmb-other-classification-publish-t1877.py',O/'dmb-other-classification-identity-t1877.json']
for p in files:
 assert p.is_file();blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1877: classify remaining 133 DMB sites and bounded local patterns\n');remotes={}
for b in branches:
 git('update-ref','refs/heads/'+b,commit,'0'*40);git('push','origin','refs/heads/'+b+':refs/heads/'+b);remotes[b]=git('ls-remote','origin','refs/heads/'+b);assert remotes[b].split()[0]==commit
assert git('rev-parse','HEAD')==identity['head'] and git('rev-parse','integration/me1')==identity['integration']
receipt={'task':'T1877','commit':commit,'branches':branches,'remote':remotes,'push_verified':True,'report_sha256':hashlib.sha256((O/'dmb-other-classification.json').read_bytes()).hexdigest()};(O/'dmb-other-classification-publication-t1877.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
