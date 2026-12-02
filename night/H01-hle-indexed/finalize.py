from pathlib import Path
import json,struct,hashlib,subprocess,bisect,re,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/H01-hle-indexed';P=R/'out/133-savedata-names-prepared';I=R/'out/night-20261201/I01-dispatch-control'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
art=json.loads((O/'artifacts.json').read_text());pre=json.loads((O/'preflight.json').read_text());ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
b,ss,syms,ph=read(Path(pre['parent_artifacts']['elf_final']['path']));c,cs,nsym,cp=read(R/art['elf_final']['path'])
source=(R/'out/night-20261201/L01-renderer-lab/finalize.py').read_text();exec(source[source.index('def init_rows'):source.index('bc=consumers')])
bc=consumers(b,ss,syms);cc=consumers(c,cs,nsym);assert {k:[(x['owner'],x['offset']) for x in v] for k,v in bc.items()}=={k:[(x['owner'],x['offset']) for x in v] for k,v in cc.items()}
put('wrapper-consumers.json',dict(status='PASS_STATIC',parent=bc,candidate=cc,symbols={k:dict(parent=syms[k],candidate=nsym[k]) for k in wr}))
sections=[]
for n in sorted(ss.keys()|cs.keys()):
 s=ss.get(n);t=cs.get(n)
 if not s or not t:sections.append(dict(section=n,presence_changed=True));continue
 if s[2]&2:
  x=b[s[4]:s[4]+s[5]] if s[1]!=8 else b'';y=c[t[4]:t[4]+t[5]] if t[1]!=8 else b''
  sections.append(dict(section=n,parent_header=s,candidate_header=t,content_equal=x==y,parent_sha256=hashlib.sha256(x).hexdigest(),candidate_sha256=hashlib.sha256(y).hexdigest()))
ctors=lambda d:{k:v for k,v in d.items() if '_GLOBAL__sub_I' in k};assert ctors(syms).keys()==ctors(nsym).keys()
initializers=dict(parent=init_rows(b,ss,syms),candidate=init_rows(c,cs,nsym));assert {k:[x['symbol'] for x in v] for k,v in initializers['parent'].items()}=={k:[x['symbol'] for x in v] for k,v in initializers['candidate'].items()}
for n in ['.tdata','.tbss']:assert ss[n][5]==cs[n][5]
raw=(R/art['elf_raw']['path']).read_bytes();patchns={};exec((I/'tools/patch_replay_libgcc.py').read_text().split('if __name__')[0],patchns);assert patchns['patch'](bytearray(raw))==c
put('libgcc-final-offsets.json',dict(status='PASS',exhaustive_output_equal=True,script_sha256=sha(I/'tools/patch_replay_libgcc.py')))
mp=(R/art['map']['path']).read_text();lines=mp.splitlines();contexts={}
for name in wr+list(ctors(nsym))+['hle_resolve133','hle_dispatch_index133','hle_dispatch_frame']:
 found=[i for i,line in enumerate(lines) if re.search(r'\b'+re.escape(name)+r'$',line.strip())];contexts[name]=[lines[max(0,i-3):i+1] for i in found]
 if not found:
  address=nsym[name][3];matches=[]
  for i,line in enumerate(lines):
   m=re.search(r'^\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+\.(?:o|a).*)$',line)
   if m and int(m[1],16)<=address<int(m[1],16)+int(m[2],16):matches.append(lines[max(0,i-1):i+1])
  contexts[name]=dict(address=hex(address),containing_inputs=matches);assert matches,name
put('provider-map.json',dict(status='READY_FOR_REVIEW',map_sha256=art['map']['sha256'],symbols=contexts,tls_inputs=[lines[i:i+3] for i,line in enumerate(lines) if line.startswith(' .tdata') or line.startswith(' .tbss')]))
put('startup-dossier.json',dict(task='T1900',status='READY_FOR_INDEPENDENT_REVIEW',artifacts=art,parent=pre['parent_artifacts'],parent_program_headers=ph,candidate_program_headers=cp,allocated_sections=sections,initializers=initializers,constructors=dict(parent=ctors(syms),candidate=ctors(nsym)),tls=[s for s in sections if s['section'] in ['.tdata','.tbss']],tls_sizes_equal=True,wrapper_consumers='wrapper-consumers.json',provider_evidence='provider-map.json',providers='554 ordered LOAD exact133;544 unchanged inputs; only lift_dispatch.o/sw_libc_shims.o ON substituted',libgcc='libgcc-final-offsets.json',declared_changes=['New hle_resolve133 and hle_dispatch_index133; existing entry ABI retained','Immutable13-spelling12-ID selector uses existing Nc TLS flags bits12..15; no added TLS size','Code/rodata shifts and relocated pointers expected; no corpus/barrer change'],pending=['Independent startup/TLS/provider review','Final ISA','Physical startup','Inherited full source-object provenance']))
put('verification.json',dict(task='T1900',variant_id='H01-hle-indexed',status='READY_FOR_PARALLEL_REVIEW_AND_ISA',artifacts=art,parent=pre['parent_artifacts'],integration_reference=json.loads((O/'repository-identity.json').read_text()),input_recipe=pre['recipe'],checks=dict(clean_link='PASS',check_nro='PASS',ordered_LOAD_554='PASS',unchanged_inputs_544='PASS',unchanged_corpus_466='PASS',libgcc_final_offsets='PASS',wrappers_consumers='PASS_STATIC',tls_sizes='PASS',constructor_order='PASS',banks='Corrected E1 banks reused under explicit T1900 authorization; not repeated'),startup_dossier=str((O/'startup-dossier.json').relative_to(R)),delivery_classification='PARTIAL_DIAGNOSTIC',provenance='New objects have compile receipts; inherited inputs hash preserved without complete source-object provenance',gates=dict(review='PENDING',isa='PENDING',physical='PENDING',ftp=False),ftp=False))
put('disk-close.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']}));print('VERIFICATION_READY',art['nro'],flush=True)
