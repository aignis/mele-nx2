exec((__import__('pathlib').Path(__file__).parent/'compose.py').read_text().split("assert shutil.disk_usage")[0])
import struct,bisect
rec=json.loads((E/'compose-recipe.json').read_text())
for path,row in rec['artifacts'].items():assert sha(R/path)==row['sha256'],path
assert (O/'renderer_lab_v1.h').read_bytes()==(R/rec['interface']).read_bytes()
put('reused-bank-identity.json',dict(status='PASS_ARTIFACT_HASHES',recipe=item(E/'compose-recipe.json'),artifacts=rec['artifacts'],tests=rec['tests'],limits='Banks reused, not repeated; physical coverage remains unproved'))
art=json.loads((O/'artifacts.json').read_text());helper=(R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text();ns={};exec(helper.split("base=R/'133-savedata")[0],ns);read=ns['read']
b,ss,syms,ph=read(P/'133-savedata-names-ME1-nx2.elf');c,cs,nsym,cp=read(R/art['elf_final']['path'])
sections=[]
for n in sorted(ss.keys()|cs.keys()):
 s=ss.get(n);t=cs.get(n)
 if not s or not t:sections.append(dict(section=n,presence_changed=True));continue
 if s[2]&2:
  x=b[s[4]:s[4]+s[5]] if s[1]!=8 else b'';y=c[t[4]:t[4]+t[5]] if t[1]!=8 else b''
  sections.append(dict(section=n,base_header=s,candidate_header=t,content_equal=x==y,base_sha256=hashlib.sha256(x).hexdigest(),candidate_sha256=hashlib.sha256(y).hexdigest()))
def init_rows(data,secs,symbols):
 out={};byva={v[3]:k for k,v in symbols.items() if v[3]}
 for n in ['.init_array','.fini_array','.preinit_array']:
  s=secs.get(n)
  if s:out[n]=[dict(address=hex(v[0]),symbol=byva.get(v[0])) for v in struct.iter_unpack('<Q',data[s[4]:s[4]+s[5]])]
 return out
wr=['__wrap_nvIoctl','__wrap_nvIoctl2','__wrap_pthread_create','threadCreate','threadStart']
# Scan all executable words for direct B/BL consumers of the effective wrappers.
def consumers(data,secs,symbols):
 targets={symbols[k][3]:k for k in wr};rows={k:[] for k in wr};funcs=sorted((v[3],v[4],k) for k,v in symbols.items() if v[0]&15==2 and v[4]);starts=[x[0] for x in funcs]
 for s in secs.values():
  if s[1]==8 or not s[2]&4:continue
  for i,(w,) in enumerate(struct.iter_unpack('<I',data[s[4]:s[4]+s[5]-s[5]%4])):
   if w&0x7c000000!=0x14000000:continue
   d=w&0x3ffffff;d=d-(1<<26) if d&(1<<25) else d;pc=s[3]+4*i;target=pc+4*d
   if target in targets:
    j=bisect.bisect_right(starts,pc)-1;f=funcs[j] if j>=0 else (0,0,'?');rows[targets[target]].append(dict(site=hex(pc),owner=f[2],offset=pc-f[0]))
 return rows
bc=consumers(b,ss,syms);cc=consumers(c,cs,nsym);assert all(cc[k] for k in wr)
l=json.loads((O/'link-command.json').read_text());old=json.loads((R/'out/139-no-stack-dmb/link-inputs/link-command.json').read_text())
wraps=lambda cmd:sorted(w for a in cmd for w in a.split(',') if w.startswith('--wrap='))
assert wraps(l['command'])==wraps(old['command'])
put('wrapper-consumers.json',dict(status='READY_FOR_REVIEW',elf_sha256=art['elf_final']['sha256'],wrappers_options_exact=True,base=bc,candidate=cc,counts_equal={k:len(bc[k])==len(cc[k]) for k in wr},symbol_providers={k:dict(base=syms.get(k),candidate=nsym.get(k)) for k in wr}))
put('startup-dossier.json',dict(task='T1772',status='READY_FOR_INDEPENDENT_REVIEW',artifacts=art,base_elf=item(P/'133-savedata-names-ME1-nx2.elf'),base_program_headers=ph,candidate_program_headers=cp,allocated_sections=sections,initializers=dict(base=init_rows(b,ss,syms),candidate=init_rows(c,cs,nsym)),constructors=dict(base={k:v for k,v in syms.items() if '_GLOBAL__sub_I' in k},candidate={k:v for k,v in nsym.items() if '_GLOBAL__sub_I' in k}),tls=[x for x in sections if x['section'] in ['.tdata','.tbss']],threads_stacks='All runtime objects except lift_overlay.o and all libraries except renderer preserved byte-identical; provider and direct consumers listed separately',OFF='Provider initial option zero, capture enabled; requests staged until CP drain plus WaitGpuIdle; adapter does not apply; T351 rejected',renderer_audit=item(E/'audit.json'),declared_changes=['13 renderer archive replacements (exit_hooks identical)','lift_overlay.o including renderer_overlay.c helper, ABI104 bit2 menu and existing real metrics','Code/data addresses, relocations, unwind and build identity from clean link','No CPU delta, driver delta, clock delta or new LOAD'],pending=['Physical OFF equivalence and OFF/ON/OFF live game transitions','Independent relocated constructor/consumer review and ISA','Inherited full source-object provenance'],source_object_proof='PARTIAL_DIAGNOSTIC'))
repo='/home/icasula/e1-spin-fastpath/src';git=lambda *a:subprocess.check_output(['git','-C',repo,*a],text=True).strip();ref=git('rev-parse','integration/me1');remote=git('ls-remote','origin','refs/heads/integration/me1')
put('verification.json',dict(task='T1772',variant_id='L01-renderer-lab',status='READY_FOR_PARALLEL_REVIEW_AND_ISA',artifacts=art,integration_reference=dict(repository=repo,ref='integration/me1',commit=ref,remote=remote,checkout_unmodified=True),base='133 exact effective objects; corrected wrapper link options inherited from accepted 139',checks=dict(clean_link='PASS',check_nro='PASS',ordered_LOAD_554='PASS',archive_unchanged_members='PASS',adapter='PASS_HOST_ASAN_UBSAN updated ABI104 bit2, T351 rejected, OFF initial',renderer_banks='Reused valid producer banks by artifact hashes; CPU/GPU doubles, not physical transitions'),recipe=item(E/'compose-recipe.json'),selected_objects='out/night-20261201/L01-renderer-lab/selected-objects.json',startup_dossier='out/night-20261201/L01-renderer-lab/startup-dossier.json',wrapper_consumers='out/night-20261201/L01-renderer-lab/wrapper-consumers.json',delivery_classification='PARTIAL_DIAGNOSTIC',gates=dict(review='PENDING',isa='PENDING',physical='PENDING',ftp=False),pending_fields=dict(physical_diagnostic_ms=None,global_savings_percent=None,physical_OFF_equivalence=None),gain='Global savings and 5 percent threshold not accredited',ftp=False))
print('VERIFICATION_READY',art['nro'])
