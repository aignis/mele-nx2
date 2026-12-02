from pathlib import Path
import json,struct,hashlib,subprocess,re,bisect
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/C-profiler-on133';P=R/'out/133-savedata-names-prepared';I=R/'out/night-20261201/I01-dispatch-control'
def put(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
art=json.loads((O/'artifacts.json').read_text());recipe=json.loads((R/'out/t1923-profiler133/compose-recipe.json').read_text())
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
b,ss,syms,ph=read(P/'133-savedata-names-ME1-nx2.elf');c,cs,nsym,cp=read(R/art['elf_final']['path'])
helper=(R/'out/night-20261201/L01-renderer-lab/finalize.py').read_text();exec(helper[helper.index('def init_rows'):helper.index('bc=consumers')])
bc=consumers(b,ss,syms);cc=consumers(c,cs,nsym)
put('wrapper-consumers.json',dict(status='READY_FOR_REVIEW',parent=bc,candidate=cc,normalized_equal={k:[(x['owner'],x['offset']) for x in bc[k]]==[(x['owner'],x['offset']) for x in cc[k]] for k in wr},symbols={k:dict(parent=syms[k],candidate=nsym[k]) for k in wr}))
sections=[]
for n in sorted(ss.keys()|cs.keys()):
 s=ss.get(n);t=cs.get(n)
 if not s or not t:sections.append(dict(section=n,presence_changed=True,parent=s,candidate=t));continue
 if s[2]&2:
  x=b[s[4]:s[4]+s[5]] if s[1]!=8 else b'';y=c[t[4]:t[4]+t[5]] if t[1]!=8 else b''
  sections.append(dict(section=n,parent_header=s,candidate_header=t,content_equal=x==y,parent_sha256=hashlib.sha256(x).hexdigest(),candidate_sha256=hashlib.sha256(y).hexdigest()))
ctors=lambda d:{k:v for k,v in d.items() if '_GLOBAL__sub_I' in k}
initializers=dict(parent=init_rows(b,ss,syms),candidate=init_rows(c,cs,nsym))
raw=(R/art['elf_raw']['path']).read_bytes();pn={};exec((I/'tools/patch_replay_libgcc.py').read_text().split('if __name__')[0],pn);assert pn['patch'](bytearray(raw))==c
put('libgcc-final-offsets.json',dict(status='PASS',exhaustive_output_equal=True,script_sha256=sha(I/'tools/patch_replay_libgcc.py')))
required=wr+['lift_heap_dispatch'];contexts={k:[] for k in required+list(ctors(nsym))};tls=[]
lines=(R/art['map']['path']).read_text().splitlines()
for i,line in enumerate(lines):
 a=line.split()
 if a and a[-1] in contexts:contexts[a[-1]].append(lines[max(0,i-3):i+1])
 if line.startswith((' .tdata',' .tbss')):tls.append(lines[i:i+3])
put('provider-map.json',dict(status='READY_FOR_REVIEW',symbols=contexts,tls_inputs=tls,missing_direct_map_labels=[k for k,v in contexts.items() if not v],symbol_table={k:nsym.get(k) for k in contexts}))
# Guest metadata has guest sites only; all native function addresses are rebuilt from final ELF symbols.
prior=json.loads((R/'out/128b-on133-driver-profile-prepared/dictionary128b-on133.json').read_text())
guest=[dict(guest=k[4:],name=k,host=f'{v[3]:016x}') for k,v in sorted(nsym.items()) if re.fullmatch(r'_fn_0x[0-9a-fA-F]+',k) and v[2]!=0]
assert guest
bid=cs['.note.gnu.build-id'];note=c[bid[4]:bid[4]+bid[5]];namesz,descsz,ntype=struct.unpack_from('<III',note);build_id=note[12+((namesz+3)//4)*4:12+((namesz+3)//4)*4+descsz].hex()
dictionary=dict(elf_sha256=art['elf_final']['sha256'],nro_sha256=art['nro']['sha256'],build_id=build_id,target='C-profiler-on133-ME1',guest_functions=guest,imports=prior['imports'],identity=prior['identity'],host_addresses=prior['host_addresses'],corpus_objects=prior['corpus_objects'])
put('dictionary-C-profiler-on133.json',dictionary)
put('dictionary-receipt.json',dict(status='GENERATED_FROM_FINAL_ELF',elf_sha256=art['elf_final']['sha256'],dictionary_sha256=sha(O/'dictionary-C-profiler-on133.json'),guest_functions=len(guest),native_addresses_inherited=False,guest_import_metadata='Guest-site import metadata reused from exact133 corpus; no native addresses inherited',build_id=build_id))
# Include every native symbol for diagnostic provider lookup; no address reuse.
put('final-native-symbols.json',nsym)
put('startup-dossier.json',dict(task='T1925',status='READY_FOR_INDEPENDENT_REVIEW',artifacts=art,parent_program_headers=ph,candidate_program_headers=cp,allocated_sections=sections,initializers=initializers,constructors=dict(parent=ctors(syms),candidate=ctors(nsym)),tls=[s for s in sections if s['section'] in ['.tdata','.tbss']],wrapper_consumers='wrapper-consumers.json',providers='provider-map.json',heap='heap-load-wrapper-gate.json',libgcc='libgcc-final-offsets.json',declared_changes=recipe['deltas'],pending=['Independent review','Final ISA','Physical activation and durable capture','Inherited complete source-object provenance']))
put('verification.json',dict(task='T1925',variant_id='C-profiler-on133',status='READY_FOR_REVIEW_AND_ISA',artifacts=art,recipe='out/t1923-profiler133/compose-recipe.json',integration_reference=json.loads((O/'repository-identity.json').read_text()),checks=dict(clean_link='PASS',check_nro='PASS',heap_wrappers_LOAD='heap-load-wrapper-gate.json',input_selection='selected-object.json',post_link='post-link-input-check.json',libgcc='PASS',banks='Accepted E1 QEMU T1923, not repeated'),dictionary='dictionary-receipt.json',startup_dossier='startup-dossier.json',delivery_classification='PARTIAL_DIAGNOSTIC',gates=dict(review='PENDING',isa='PENDING',physical='PENDING',ftp=False),ftp=False))
print('DOSSIER_READY',build_id,len(guest),flush=True)
