"""Freeze I01: exact 133 inputs plus dispatch counter1a+hash1b. No build."""
import hashlib,json,shutil,datetime,struct
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2'); P=R/'out/133-savedata-names-prepared'; N=R/'out/night-20261201/N03-indirect-hash'; O=R/'out/night-20261201/I01-dispatch-control'; H=R/'out/night-20261201/indirect-hash'
O.mkdir(exist_ok=True,parents=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else R/p
m=read(R/'out/139-no-stack-dmb/base-133-manifest.json'); pf=read(N/'preflight.json'); rec=read(H/'compose-recipe.json');receipt=read(P/'receipt.json')
art={}
for k,suffix,hkey in [('nro','.nro','base_nro_sha256'),('elf_final','-nx2.elf','base_elf_sha256'),('map','.map','base_map_sha256')]:
 p=P/('133-savedata-names-ME1'+suffix);assert sha(p)==m[hkey];art[k]=item(p)
loads=[x.strip() for x in resolve(art['map']['path']).read_text().splitlines() if x.startswith('LOAD ')]
assert loads==m['load_lines_554'] and len(loads)==554
rsp=P/'corpus.rsp';corpus=rsp.read_text().splitlines();assert len(corpus)==466
assert corpus==[x['path'] for x in m['corpus_objects_466']]
frozen=[]
for x in m['corpus_objects_466']+m['runtime_objects_66']:
 p=Path(x['path']);assert sha(p)==x['sha256'],str(p)
 if x in m['runtime_objects_66']:assert receipt['runtime'][x['name']]==x['sha256']
 else:assert receipt['corpus'][str(p)]==x['sha256']
 frozen.append(item(p))
for p,h in m['effective_archives_14'].items():
 assert sha(Path(p))==h,p;frozen.append(item(Path(p)))
assert len(frozen)==546
obj=resolve(rec['object']);assert sha(obj)==rec['object_sha256']
assert sha(resolve(rec['receipt']))==rec['receipt_sha256']
before=next(x for x in frozen[466:532] if Path(x['path']).name=='dispatch_gen.o')
assert before['sha256']=='c5a5820fd488a85d2e0aaa5819c6c3d60953efc0a4de3bdd0eec2f5d0d079f91'
put('frozen-inputs.json',frozen);put('selected-object.json',[dict(name='dispatch_gen.o',before=before,after=item(obj))]);put('expected-loads.json',loads)
cmd=read(N/'link-command.json')['command'].copy();build='/mnt/v/masseffect/build/t1789-I01';cwd='/tmp/me1-build/t1789-I01';target='I01-dispatch-control-ME1'
for i,a in enumerate(cmd):
 if a.startswith('@'):cmd[i]='@'+str(rsp)
 elif a.startswith('-Wl,-Map,'):cmd[i]='-Wl,-Map,'+build+'/'+target+'.map'
 elif i and cmd[i-1]=='-o':cmd[i]=build+'/'+target+'.elf'
assert [x for x in cmd if x.endswith('.o')]==[x['name'] for x in m['runtime_objects_66']]
assert [x[5:] for x in loads if x[5:].endswith('.o') and not x[5:].startswith('/')]==[x['name'] for x in m['runtime_objects_66']]
put('link-command.json',dict(cwd=cwd,command=cmd,execute=False))
# Freeze automatic CRT providers as well as the 546 explicit inputs.
extras=[item(Path(x[5:])) for x in loads if x[5:].endswith('.o') and x[5:].startswith('/') and x[5:] not in corpus]
put('crt-inputs.json',extras)
# NACP from exact 133 NRO ASET, no generated metadata.
with resolve(art['nro']['path']).open('rb') as f:
 f.seek(0x18);size=struct.unpack('<I',f.read(4))[0];f.seek(size);aset=f.read(56);assert aset[:4]==b'ASET';off,length=struct.unpack_from('<QQ',aset,24);assert length==16384;f.seek(size+off);nacp=f.read(length)
(O/(target+'.nacp')).write_bytes(nacp)
evidence=[]
for root,names,prefix in [(P,['receipt.json','isa-final.json','review-final.txt','link-command.json'],'parent/'),(H,['compose-recipe.json','compile-receipt.json','results.json','transform-analysis.json','isa-object.json'],'producer/')]:
 for n in names:
  dst=O/(prefix+n);dst.parent.mkdir(exist_ok=True);shutil.copy2(root/n,dst);evidence.append(item(dst))
tools=[]
for x in pf['tool_identities']:
 p=Path(x['path']);assert sha(p)==x['sha256']
 if p.parent.name=='tools':
  dst=O/'tools'/p.name;dst.parent.mkdir(exist_ok=True);shutil.copy2(p,dst);p=dst
 tools.append(item(p))
n03=read(N/'frozen-inputs.json');diff=[dict(name=Path(a['path']).name,I01_sha256=a['sha256'],N03_sha256=b['sha256']) for a,b in zip(frozen,n03) if a['sha256']!=b['sha256']]
put('differences-vs-N03.json',diff)
put('preflight.json',dict(task='T1789',status='INPUTS_FROZEN_READY_FOR_E2_LINK',objects_ready=True,interface='I01-dispatch-control-preflight-v1',parent='133',parent_artifacts=art,recipe=item(H/'compose-recipe.json'),frozen_inputs=item(O/'frozen-inputs.json'),counts=dict(corpus=466,runtime=66,archives=14),unchanged_inputs=545,substitution=read(O/'selected-object.json'),link_command=item(O/'link-command.json'),corpus_response=item(rsp),expected_ordered_LOAD=item(O/'expected-loads.json'),LOAD_count=554,crt_inputs=item(O/'crt-inputs.json'),parent_nacp=item(O/(target+'.nacp')),tool_identities=tools,reusable_evidence=evidence,base_manifest=item(R/'out/139-no-stack-dmb/base-133-manifest.json'),template=item(N/'preflight.json'),differences_vs_133=['Only dispatch_gen.o replaced: both counter1a gated counting/cadence/reentry and hash1b immutable index; not a hash-only comparison','All 466 exact 133 corpus objects and DMB bytes retained; other 65 runtime objects, 14 archives, wrappers, renderer, driver and startup inputs preserved'],differences_vs_N03=dict(dispatch_object_identical=True,corpus='Exact 133 corpus instead of N01/139 stack-DMB-weakened corpus',base_input_hash_differences=item(O/'differences-vs-N03.json'),note='Dispatcher baseline differs between frozen parent lists; selected dispatch object is identical'),staging=dict(cwd=cwd,outputs=build,operations=['Create empty staging directory; verify all frozen, CRT, recipe, receipt and tool hashes','Copy 66 runtime objects by basename and substitute only selected dispatch_gen.o; verify resulting hashes','Execute exact link-command.json with integration/me1 repository identity verified; never rebuild','Require 554 exact ordered map LOAD records matching expected-loads.json','Patch raw ELF using frozen patch_replay_libgcc.py, use extracted exact 133 NACP and frozen elf2nro','Run check_nro then independent startup/review and final ISA gates before any delivery']),integration_reference=pf['integration_reference'],limits=['PREFLIGHT ONLY; no final link/check_nro/ISA approval','PARTIAL_DIAGNOSTIC inherited source-object provenance','Producer banks reused, no new functional banks or physical benefit claimed','No compilation, link, FTP or dependency on T1788'],ftp=False))
print('READY I01',len(frozen),'inputs; differences vs N03 parent',len(diff),'NACP',sha(O/(target+'.nacp')))
