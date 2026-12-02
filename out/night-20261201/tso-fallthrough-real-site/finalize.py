from pathlib import Path
import json,hashlib,subprocess,datetime,shutil,os
O=Path(__file__).resolve().parent;R=O.parents[2];q=O.parent/'tso-fallthrough-real-site.json';d=json.loads(q.read_text());inv=json.loads((O/'inventory.json').read_text());repo='/home/icasula/e1-spin-fastpath/src'
# Read-only final inspection of actual linked veneers; no assembler/link invocation.
exec((O/'analyze.py').read_text().split('src=Path(')[0])
e=ELF(R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf');ven=[]
for target,expected in sorted({(x['decoded_target'],x['expected_target']) for x in inv['relocations'] if 'decoded_target' in x and not x['direct_target_match']}):
 words=list(__import__('struct').unpack('<IIII',e.at(target,16)));w,a=words[:2];imm=((w>>5)&0x7ffff)*4+((w>>29)&3);imm=imm-(1<<21) if imm&(1<<20) else imm;decoded=(target&~4095)+(imm<<12)+((a>>10)&4095);assert w&0x9f00001f==0x90000010 and a&0xffc003ff==0x91000210 and words[2]==0xd61f0200 and decoded==expected;ven.append(dict(va=hex(target),expected=hex(expected),decoded_target=hex(decoded),words=[hex(w) for w in words],status='PASS_ADRP_ADD_BR_X16_VENEER'))
put('linked-intermediate-targets.json',ven)
# Preserve selected-site raw instruction witness independent of source spelling.
a=d['plan'];pc=int(a['old_test_va'],16);ws=list(__import__('struct').unpack('<9I',e.at(pc-8,36)));assert ws==[0x91000e07,0xca1000e7,0x36200087,0xb8706b99,0xd50339bf,0x14000003,0x8b100387,0xb8bfc0f9,0xaa1803f0],ws
put('selected-site-words.json',dict(start=hex(pc-8),words=[hex(w) for w in ws],independent_width_bytes=1<<((ws[3]>>30)&3),plain_and_ordered_Rt=ws[3]&31,ordered_Rt=ws[7]&31))
resolved=sum(x.get('direct_target_match',False) for x in inv['relocations']);d['identity'].pop('relocated_instructions_verified',None);d['identity']['relocation_records_inventoried']=len(inv['relocations']);d['identity']['direct_relocation_targets_resolved']=resolved;d['identity']['intermediate_targets_unresolved']=0;d['identity']['veneer_targets_resolved']=len(ven)
d['blockers']=[b for b in d['blockers'] if not b.startswith('CALL26 destinations')]
d['limits']=['Source-to-object historical compile receipt absent; structural label/size agreement plus exact selected-site words and nonrelocated function-byte equality provide bounded binding only.','No corpus-wide external address-taken or indirect-entry scan performed within first-cut budget. All labels, source control transfers and object relocations for this function are in inventory; no claim of exhaustive runtime entry proof.','CFI absence applies to frozen source function and inherited object, not complete final executable unwind/fault metadata.','Original object CALL edges in inventory retain relocation placeholders; use relocation records and decoded final destinations for effective calls.','Candidate instruction map is a proposal, not effective emitted metadata. Deleted original slow-return B maps to candidate return B; no arbitrary-PC corruption assumption required.']
d['first_cut_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();d['command_budget']='Under20 tool/shell batches; first cut, no compile/link/test execution.'
for name in ['tso-fallthrough-model.json','tso-fallthrough-bank/verification.json']:
 ref=json.loads((O.parent/name).read_text());expected=ref.get('references',ref.get('inputs',{}));
 for rel,h in expected.items():
  if rel in d['inputs']:assert d['inputs'][rel]==h,(rel,h,d['inputs'][rel])
d['evidence']={str(p.relative_to(R)):sha(p) for p in O.iterdir() if p.is_file() and p.name!='publication.json'};q.write_text(json.dumps(d,indent=2)+'\n')
# Isolated Git index: neither working checkout nor integration branch changes.
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1883-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
head=git('rev-parse','HEAD');integration=git('rev-parse','integration/me1');parent='cb72211ec9fc39800bfeb79a73a8f3a4806d2958';git('read-tree',parent)
files=[q,*[p for p in O.iterdir() if p.is_file() and p.name!='publication.json']]
for p in files:
 assert p.stat().st_size<8*1024**2
 blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1883: inventory real TSO fallthrough site and explicit entry/fault blockers\n');rem={}
for b in ['e2/t1883-tso-real-site','entrega/1883-tso-real-site']:
 git('update-ref','refs/heads/'+b,commit,parent);git('push','origin','refs/heads/'+b+':refs/heads/'+b);rem[b]=git('ls-remote','origin','refs/heads/'+b);assert rem[b].split()[0]==commit
assert git('rev-parse','HEAD')==head and git('rev-parse','integration/me1')==integration
(O/'publication.json').write_text(json.dumps(dict(commit=commit,push_verified=True,remote=rem,free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},files={str(p.relative_to(R)):sha(p) for p in files}),indent=2)+'\n');print(json.dumps(dict(commit=commit,push_verified=True,status=d['status'],labels=d['inventory']['labels'],relocations=len(inv['relocations']),intermediate_targets=ven)))
